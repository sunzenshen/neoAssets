"""Compile exported viewmodel SMDs using Valve's Source SDK 2013 studiomdl.

Run with Python 3: compile_viewmodels.py PROJECT [PROJECT ...] --compiler PATH --game PATH

Each PROJECT is a folder beside this script that contains one .qc file (it may $include a shared GUN/viewmodel.qci).
The game path must contain gameinfo.txt.
Compilation uses a temporary game configuration because SDK tools cannot resolve the client's appid search path.
The resulting model files are copied to the chosen destination, while gameinfo.txt is not changed.
The output is one line per call: how many files were installed and where, and for each model whether it matches the copy in
neo/models/weapons/ (the repo copy). A compile with no change can still differ from the repo copy by a few bytes,
because studiomdl leaves some pointer slots in the .mdl uninitialized: "same animations as repo" says that is all
it is. Commit a compiled model only when it says CHANGED or new: the run then prints the command that copies it into
the repo. --verbose prints the studiomdl text and each path.
"""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

NOISE_BYTES = 24  # a .mdl of the same size that differs in no more bytes than this is a no-op compile
QUIET_TAIL = 15  # lines of studiomdl text shown when it fails


def repo_state(compiled, repo):
    """How a compiled model (a list of its files) compares with the repo copy: "identical to repo", "same animations
    as repo (N noise bytes only)", "CHANGED" or "new (not in repo)"."""
    noise = 0
    for path in compiled:
        old = repo / path.name
        if not old.is_file():
            return 'new (not in repo)'
        new_bytes, old_bytes = path.read_bytes(), old.read_bytes()
        if new_bytes == old_bytes:
            continue
        differing = sum(a != b for a, b in zip(new_bytes, old_bytes)) if len(new_bytes) == len(old_bytes) else None
        if path.suffix != '.mdl' or differing is None or differing > NOISE_BYTES:
            return 'CHANGED'
        noise = differing
    return 'same animations as repo (%d noise bytes only)' % noise if noise else 'identical to repo'


def copy_command(destination, name, repo):
    """The command that copies the compiled files of one model from the game directory into the repo."""
    if os.name == 'nt':
        return 'copy "%s" "%s"' % (destination / (name + '.*'), repo)
    return 'cp %s %s/' % (shlex.quote(str(destination / name)) + '.*', shlex.quote(str(repo)))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('sources', nargs='+', metavar='PROJECT',
                        help='Project folder beside this script, such as jinrai_tachi')
    parser.add_argument('--compiler', type=Path, required=True,
                        help='Path to studiomdl.exe in the Source SDK Base 2013 Multiplayer bin folder')
    parser.add_argument('--game', type=Path, required=True,
                        help='Destination neo game directory (contains gameinfo.txt)')
    parser.add_argument('--verbose', action='store_true', help='Print the studiomdl text and each installed path')
    args = parser.parse_args()
    compiler = args.compiler.resolve()
    game = args.game.resolve()
    if not compiler.is_file():
        parser.error('Compiler does not exist: ' + str(compiler))
    if not (game / 'gameinfo.txt').is_file():
        parser.error('Game directory must contain gameinfo.txt: ' + str(game))
    root = Path(__file__).resolve().parent
    qcs = []
    for source in args.sources:
        found = sorted((root / source).glob('*.qc'))
        if len(found) != 1:
            parser.error('Project folder must contain one .qc file: ' + source)
        qcs.append(found[0])
    with tempfile.TemporaryDirectory(prefix='neo-viewmodel-') as temporary:
        staging = Path(temporary)
        (staging / 'gameinfo.txt').write_text(
            '"GameInfo" { "game" "Viewmodel compile" "FileSystem" { '
            '"SteamAppId" "243750" "SearchPaths" { '
            '"Game" "|gameinfo_path|." } } }\n', encoding='ascii')
        outputs, states, to_commit = [], [], []
        repo = root.parents[1] / 'models/weapons'
        for qc in qcs:
            name = qc.stem
            run = subprocess.run([str(compiler), '-nop4', '-game', str(staging), str(qc)], check=False, text=True,
                                 **({} if args.verbose else {'stdout': subprocess.PIPE, 'stderr': subprocess.STDOUT}))
            if run.returncode:
                if run.stdout:
                    print('\n'.join(run.stdout.splitlines()[-QUIET_TAIL:]))
                sys.exit('studiomdl failed on %s (exit code %d): fix the lines above' % (qc.name, run.returncode))
            for extension in ('.mdl', '.vvd', '.dx90.vtx'):
                path = staging / 'models/weapons' / (name + extension)
                if not path.is_file():
                    raise RuntimeError('Compiler did not create ' + str(path))
            outputs.extend((staging / 'models/weapons').glob(name + '.*'))
            state = repo_state([path for path in outputs if path.stem.partition('.')[0] == name], repo)
            states.append('%s %s' % (name, state))
            if state == 'CHANGED' or state.startswith('new'):
                to_commit.append(name)
        destination = game / 'models/weapons'
        destination.mkdir(parents=True, exist_ok=True)
        for path in outputs:
            shutil.copy2(path, destination / path.name)
            if args.verbose:
                print('Installed', destination / path.name)
        print('Installed %d files in %s: %s' % (len(outputs), destination, '; '.join(states)))
        for name in to_commit if destination != repo else ():
            print('To commit %s, copy it into the repo: %s' % (name, copy_command(destination, name, repo)))


if __name__ == '__main__':
    main()
