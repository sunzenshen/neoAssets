"""Export the saved viewmodel animations and compile both teams' models.

Run: PYTHON build_all_viewmodels.py [GUN ...] [--export-only | --compile-only] [--edit-shipped] [--dry-run] [--verbose]
PYTHON is the Python of README, Setup step 5: one that has bpy, or any Python 3.8 or newer with blender on PATH.
The first line of every run says which: "Python: PATH, bpy 5.2.3" or "Python: PATH, no bpy (blender found on PATH)".
An export ends with "Files to commit:" (the files it changed or created) or "Nothing changed", and a failure prints one
line that starts with EXPORT FAILED or COMPILE FAILED. The default output keeps the lines that need a person: one line
per gun, every warning, every change. --verbose adds the checks that passed, the Blender and Source Tools lines and
the whole phases text.
A gun brings its family variants, which compile its glued clips.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'viewmodels.blend'
TEAMS = ('jinrai', 'nsf')


def has_bpy():
    return importlib.util.find_spec('bpy') is not None


def bpy_imports():
    try:
        import bpy  # noqa: F401
    except Exception:
        return False
    return True


def python_line():
    """The Python that runs this build and whether it has bpy: the first thing a failing run needs to show."""
    if not has_bpy():
        return f'Python: {sys.executable}, no bpy' + (' (blender found on PATH)' if shutil.which('blender') else '')
    try:
        import bpy
    except Exception as problem:  # installed but broken: the export can still run in blender on PATH
        return f'Python: {sys.executable}, bpy import failed: {" ".join(str(problem).split())}'
    return f'Python: {sys.executable}, bpy {bpy.app.version_string}'


def open_export():
    import bpy
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))
    import export_viewmodels as export

    if bpy.app.version < (5, 2, 3):
        raise RuntimeError('Blender 5.2.3 or newer is required')
    scenes = export.open_scenes(SOURCE)
    if Path(bpy.data.filepath).resolve() != SOURCE or bpy.context.screen is None or not hasattr(bpy.types.Scene, 'vs'):
        raise RuntimeError('Could not open viewmodels.blend with Blender Source Tools')
    return export, scenes


def export_guns(export, scenes, guns, edit_shipped=False):
    export.check_images()
    markers = {scene.name: export.read_markers(scene) for scene in scenes}
    projects, checked = [], []
    for gun in guns:
        project = ROOT / ('jinrai_' + gun)
        try:
            scene = scenes[project.name]
            export.project_rig(scene)
            export.check_limits([scene], summary=export.VERBOSE)
            checked.append(scene)
            projects.append((export.family_base(project) is not None, project))
        except Exception as problem:
            raise RuntimeError(f'{project.name}: {problem}') from problem
    if not export.VERBOSE:
        print('ROM CHECK (range of motion)', len(checked), 'projects, no clamped pose')
    for _, project in sorted(projects):
        export.detail(f'Exporting {project.name}')
        try:
            export.export_project(project, export.open_scenes(SOURCE, keep=project.name), edit_shipped, markers=markers)
        except Exception as problem:
            raise RuntimeError(f'{project.name}: {problem}') from problem


COMPILER_HELP = '(README, Setup step 6; on Linux the Wine wrapper is in Compiling models)'


def find_compiler():
    """The compiler path, or None when no compiler file is found."""
    compiler = os.environ.get('NEO_VIEWMODEL_COMPILER') or shutil.which('studiomdl')
    if not compiler and os.name == 'nt':
        steam = Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Steam'
        compiler = steam / 'steamapps/common/Source SDK Base 2013 Multiplayer/bin/studiomdl.exe'
    return Path(compiler).expanduser().resolve() if compiler and Path(compiler).expanduser().is_file() else None


def game_dir():
    return Path(os.environ.get('NEO_VIEWMODEL_GAME', ROOT.parents[3] / 'neo/game/neo')).expanduser().resolve()


def find_game():
    """The game directory, or None when it holds no gameinfo.txt."""
    return game_dir() if (game_dir() / 'gameinfo.txt').is_file() else None


def compiler_problem():
    """One line: the compiler is not set, or is set to a missing file (README, Setup step 6)."""
    variable = os.environ.get('NEO_VIEWMODEL_COMPILER')
    if variable:
        return f'NEO_VIEWMODEL_COMPILER is set to {variable}, which is not a file: fix the path ' + COMPILER_HELP
    return 'NEO_VIEWMODEL_COMPILER is not set and no studiomdl is on PATH: set it to the SDK 2013 Multiplayer ' \
           'compiler or a Wine wrapper ' + COMPILER_HELP


def game_problem():
    variable = os.environ.get('NEO_VIEWMODEL_GAME')
    if variable:
        return f'NEO_VIEWMODEL_GAME is set to {variable}, which has no gameinfo.txt: fix the path ' \
               '(README, Setup step 6)'
    return f'NEO_VIEWMODEL_GAME is not set and {game_dir()} has no gameinfo.txt: set it to the game/neo folder of ' \
           'your neo checkout (README, Setup step 6)'


def compile_command():
    compiler, game = find_compiler(), find_game()
    if not compiler:
        raise RuntimeError(compiler_problem())
    if not game:
        raise RuntimeError(game_problem())
    return [sys.executable, str(ROOT / 'compile_viewmodels.py'), '--compiler', str(compiler), '--game', str(game)]


def main():
    sys.stdout.reconfigure(line_buffering=True)
    worker = '--python' in sys.argv and '--' in sys.argv
    argv = sys.argv[sys.argv.index('--') + 1:] if worker else sys.argv[1:]
    available = {qc.parent.name.partition('_')[2] for team in TEAMS for qc in ROOT.glob(f'{team}_*/*.qc')}
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('guns', nargs='*', help='Gun folder suffixes, such as tachi or zr68c (default: all)')
    stages = parser.add_mutually_exclusive_group()
    stages.add_argument('--export-only', action='store_true', help='Export animations without compiling')
    stages.add_argument('--compile-only', action='store_true', help='Compile the existing exports')
    parser.add_argument('--edit-shipped', action='store_true',
                        help='Keep an edit of a shipped slot (reload, draw, ...) instead of failing; both teams '
                        'then get the edited clip (README, Exporting animations)')
    parser.add_argument('--verbose', action='store_true', help='Also print the checks that passed, the Blender and '
                        'Source Tools lines and the whole phases text')
    parser.add_argument('--dry-run', action='store_true', help='List the selected work without opening the .blend')
    args = parser.parse_intermixed_args(argv)
    if args.compile_only and args.edit_shipped:
        parser.error('--edit-shipped has no effect with --compile-only')
    guns = list(dict.fromkeys(args.guns)) or sorted(available)
    for gun in list(guns):
        guns += [other for other in sorted(available - set(guns)) if any(
            f'"../jinrai_{gun}/glued.qci"' in qc.read_text() for qc in ROOT.glob(f'jinrai_{other}/*.qc'))]
    if unknown := sorted(set(guns) - available):
        parser.error('Unknown guns: ' + ', '.join(unknown) + '. Valid guns: ' + ', '.join(sorted(available)))
    action = 'export' if args.export_only else 'compile' if args.compile_only else 'export and compile'
    if not worker:
        print(python_line())
    if args.dry_run:
        export_problem = not args.compile_only and not bpy_imports() and not shutil.which('blender')
        if export_problem:
            print('SETUP: this Python cannot export: no working bpy and no blender on PATH (README, Setup step 5)')
        compile_problem = False
        if not args.export_only:
            compiler, game = find_compiler(), find_game()
            print(f'COMPILER {compiler}' if compiler else compiler_problem())
            print(f'GAME {game}' if game else game_problem())
            compile_problem = not (compiler and game)
        print(*(f'Would {action} {gun}' for gun in guns), sep='\n')
        print(f'{len(guns)} gun{"" if len(guns) == 1 else "s"} selected')
        flags = ' --export-only' if args.export_only else ' --compile-only' if args.compile_only else ''
        flags += ' --edit-shipped' if args.edit_shipped else ''
        if export_problem:
            print('nothing was run; next: run this with the Python of README Setup step 5')
        elif compile_problem:
            print('nothing was run; next: set the variables above'
                  + ('' if args.compile_only else ', or add --export-only to skip the compile'))
        else:
            print(f'nothing was run; next: PYTHON build_all_viewmodels.py{flags}'
                  f'{"".join(" " + gun for gun in args.guns)}')
        return

    blender, stage, export = None, 'EXPORT', None
    try:
        if not args.compile_only:
            try:
                export, scenes = open_export()
                export.VERBOSE = args.verbose
                export.RERUN = 'PYTHON build_all_viewmodels.py%s --edit-shipped {gun}' % (
                    ' --export-only' if args.export_only else '')
            except Exception as problem:
                if worker:
                    raise
                blender = shutil.which('blender')
                if not blender:
                    no_bpy = isinstance(problem, ModuleNotFoundError) and problem.name == 'bpy'
                    reason = ' '.join(str(problem).split())
                    if not no_bpy:
                        sys.exit(f'EXPORT FAILED: Cannot start the Blender export: {reason}. Check that Blender '
                                 'Source Tools 3.4.3 is installed (README, Setup)')
                    sys.exit(f'EXPORT FAILED: This Python ({sys.executable}) has no bpy and blender is not on PATH. '
                             'Run the build with a Python 3.13 that has bpy (python -m pip install bpy==5.2.3), '
                             'or add Blender 5.2.3 or newer to PATH (README, Setup step 5)')
                print('Using blender on PATH to export (this Python cannot: ' + ' '.join(str(problem).split()) + ')',
                      flush=True)
        stage = 'COMPILE'
        command = None if args.export_only else compile_command()
        stage = 'EXPORT'
        if blender:
            result = subprocess.run([blender, '--background', '--python-exit-code', '1', '--python',
                                     str(Path(__file__).resolve()), '--', '--export-only', *guns,
                                     *(['--edit-shipped'] if args.edit_shipped else []),
                                     *(['--verbose'] if args.verbose else [])])
            if result.returncode:
                sys.exit(result.returncode)  # the export printed its own EXPORT FAILED line
        elif not args.compile_only:
            export_guns(export, scenes, guns, args.edit_shipped)
            export.print_summary()
        stage = 'COMPILE'
        for gun in guns if command else ():
            if args.compile_only:
                print(f'Compiling {gun}', flush=True)
            try:
                subprocess.run([*command, *(['--verbose'] if args.verbose else []),
                                *(f'{team}_{gun}' for team in TEAMS)],
                               check=True)
            except OSError as problem:
                raise RuntimeError(f'{gun} compile failed: {problem}') from problem
            except subprocess.CalledProcessError as problem:
                raise RuntimeError(f'{gun} compile failed (exit code {problem.returncode})') from problem
    except Exception as problem:
        if export and stage == 'EXPORT':
            export.discard_new()
        sys.exit(f'{stage} FAILED: {problem}')
    if not worker:
        print(f'Finished {action} for {len(guns)} gun' + ('' if len(guns) == 1 else 's'))


if __name__ == '__main__':
    main()
