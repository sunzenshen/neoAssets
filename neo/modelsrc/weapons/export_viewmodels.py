"""Export saved viewmodel Blender sources with Blender Source Tools.

Run: blender --background --python-exit-code 1 --python export_viewmodels.py -- PROJECT [PROJECT ...] [--edit-shipped]
Each PROJECT (such as jinrai_tachi) is a scene of viewmodels.blend beside this script, exported into the folder
of the same name, which holds the project's .qc, reference.smd and anims/. A gun has one scene, jinrai_GUN: one rig
and one action, with both teams' preview meshes (the Team toggle shows one). The NSF project nsf_GUN has no scene: it
compiles from its shipped SMDs on disk.
Requires Blender 5.2.3 or newer and Blender Source Tools 3.4.3 or newer.
This helper reads viewmodels.blend, and writes SMD exports.
glue.py beside this script, when present, adds glued clips and reload phase times (its docstring has the rules).
A family variant (a gun whose .qc includes another gun's ../jinrai_BASE/glued.qci, such as the ZR68-S with the ZR68C)
compiles the base's glued clips and authors no slot of its own: its export writes its shipped slots only (FAMILY WARN
for a slot it still has, which is not exported). Exporting a base also exports its variants.
Before any SMD is written, the range-of-motion check of rom_limits.py runs over every slot of the listed projects
and fails the export when a ROM:* constraint clamps a keyed pose; the export itself runs with ROM:* muted, so the
SMDs are the keyed poses (an active Local-Space constraint changes them by float round-off even when nothing clamps).
The shipped slots (the SMDs the project's .qc compiles from its own anims/) stay the original clips: after Source
Tools writes them, a rewrite that differs only by float round-off gets its old bytes back (KEPT), and a real change
puts every shipped SMD back and fails the export, saying what changed (the length, the frames and bones, the biggest
move and turn). To change a shipped clip on purpose, add --edit-shipped after the projects
(build_all_viewmodels.py takes the same flag): the export then prints SHIPPED CHANGED and copies the changed SMD
into the NSF project too (nsf_GUN/anims/, when its .qc compiles that slot), so both teams play the edited clip.
After the export, each authored slot (a slot the .qc does not compile from the project's own anims/) and each
shipped slot edited with --edit-shipped (against its old clip too) is compared with the shipped non-fire,
non-melee clips of its project: a PACE WARN line for each slot gives the frames, the number of bones and the
worst bone where the slot moves bones more than 10 % faster than any of them (--verbose lists each bone):
hands and the gun by world speed (the gun also by world turn), fingers by their local turn, parts on the gun
by their motion on the gun. Bones that move no vertex of reference.smd (Dummy01, Muzzle, ...) are skipped.
A warning does not fail the export.
viewmodels.blend is never saved. Each EXPORTED, COMPOSED and PHASES line says CHANGED or UNCHANGED against the file as
it was before the run; a changed phases file lists each time as old -> new. The run ends with "Files to commit:" (every
file git shows as changed or new under neo/modelsrc/weapons and neo/scripts, this run's and earlier ones) or "Nothing
changed". A failure prints one line that starts with EXPORT FAILED; a CLEANUP line before it lists the new files the
failed run had written and removed (files it rewrote stay). The output keeps one line per gun, the warnings and every
change. Add --verbose after the projects to print the rest: the Blender and Source Tools lines, the checks that passed
(SEAM, READY, PACE, FAMILY, KEPT) and the full phases text.
"""
from contextlib import contextmanager
from pathlib import Path
import ctypes
import math
import os
import re
import shlex
import subprocess
import sys
import tempfile

import bpy
from mathutils import Euler

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
if __name__ == '__main__':
    sys.modules['export_viewmodels'] = sys.modules[__name__]  # glue.py imports this file: share one set of globals
import rom_limits
if (Path(__file__).resolve().parent / 'glue.py').is_file():
    import glue
else:
    glue = None

SOURCE = 'viewmodels.blend'
FPS = 30
VERBOSE = '--verbose' in sys.argv
QUIET_TAIL = 15  # lines of Source Tools output shown when a hidden step fails
BEFORE = {}  # each file this run may write -> its bytes before the run's first write (None: a new file)


def detail(text):
    """A line that says everything is in order: only --verbose prints it."""
    if VERBOSE:
        print(text)


def flush_c():
    """Flush the C streams Blender prints through, so hidden text lands in the log and not after it."""
    crt = ctypes.CDLL('ucrtbase') if os.name == 'nt' else ctypes.CDLL(None)
    crt.fflush(None)


@contextmanager
def quiet():
    """Hide what Blender and Source Tools print, unless --verbose. If the block fails, show the last lines of it."""
    if VERBOSE:
        yield
        return
    sys.stdout.flush()
    sys.stderr.flush()
    flush_c()
    saved = os.dup(1), os.dup(2)
    log = tempfile.TemporaryFile()
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    try:
        yield
    except BaseException:
        sys.stdout.flush()
        flush_c()
        log.seek(0)
        output = log.read().decode(errors='replace').splitlines()[-QUIET_TAIL:]
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        print('\n'.join(output))
        raise
    finally:
        sys.stdout.flush()
        flush_c()
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        os.close(saved[0])
        os.close(saved[1])
        log.close()


def remember(path):
    """Call before writing path: the run compares the file with this copy."""
    BEFORE.setdefault(path, path.read_bytes() if path.is_file() else None)


def file_state(path):
    """CHANGED or UNCHANGED against the bytes before the run."""
    return 'UNCHANGED' if path.is_file() and path.read_bytes() == BEFORE[path] else 'CHANGED'


def discard_new():
    """After a failed run: delete the files it created, so a failure leaves no half-done export. Files it rewrote stay
    (git status shows them). Print one line when it removed any."""
    gone = [path for path, old in BEFORE.items() if old is None and path.is_file()]
    for path in gone:
        path.unlink()
    if gone:
        print('CLEANUP not kept: removed %d new files this run had written (%s). Files it rewrote stay: '
              'run git status' % (len(gone), ', '.join(path.name for path in gone)))


GIT_PATHS = ('neo/modelsrc/weapons', 'neo/scripts')  # where an export, or a tool run before it, writes files


def git_changes(root):
    """{path: 'new' or ''} for each file git shows as changed or untracked under GIT_PATHS, or {} outside a git
    checkout."""
    try:
        result = subprocess.run(['git', '-C', str(root), 'status', '--porcelain', '-z', '--untracked-files=all', '--',
                                 *GIT_PATHS], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return {}
    changes = {}
    for entry in result.stdout.split('\0'):
        if len(entry) > 3:
            changes[root / entry[3:]] = 'new' if entry.startswith('??') else ''
    return changes


def print_summary():
    """The end of a run: the files to commit, each relative to the repository. A file the run rewrote is listed even
    outside git; the files of an earlier run or a hand edit come from git, so they show too."""
    root = Path(__file__).resolve().parents[3]
    ran = {path for path in BEFORE if file_state(path) == 'CHANGED' and path.is_file()}
    changed = git_changes(root)
    for path in ran:
        changed.setdefault(path, 'new' if BEFORE[path] is None else '')
    if not changed:
        print('Nothing changed')
        return
    if changed and not ran:
        print('UNCHANGED in this run; the files below are uncommitted changes from an earlier run')
    elif len(changed) > len(ran):
        print('The list below is every changed file under neo/modelsrc/weapons and neo/scripts, not only this run\'s; '
              'the undo lines cover this run\'s files only.')
    print('Files to commit:')
    for path in sorted(changed):
        print('  %s%s' % (path.relative_to(root).as_posix(), ' (new)' if changed[path] else ''))
    print('Also commit the compiled models if you compiled.')
    undo = undo_lines(root, [path for path in sorted(ran) if not changed[path]],
                      [path for path in sorted(ran) if changed[path]])
    if undo:
        print(*undo, sep='\n')


def undo_lines(root, rewritten, created):
    """The commands that go back to the last commit: git checkout puts back the tracked files; it does not remove
    untracked files, so `git clean` deletes those by name. Paths are relative to the repository root. Return the
    lines."""
    def quote(text):
        return '"%s"' % text if os.name == 'nt' else shlex.quote(text)

    def names(paths):
        return ' '.join(quote(path.relative_to(root).as_posix()) for path in paths)

    lines = []
    if rewritten:
        lines.append('To go back to the last commit: git -C %s checkout -- %s' % (
            quote(root.as_posix()), names(rewritten)))
    if created:
        lines.append('%s the untracked files this run wrote (checkout leaves them): git -C %s clean -f -- %s' % (
            'Then delete' if rewritten else 'To go back, delete', quote(root.as_posix()), names(created)))
    return lines


def read_frames(path):
    """The header up to 'skeleton', and the frames as lists of bone lines."""
    lines = path.read_text(encoding='ascii').splitlines()
    start = lines.index('skeleton')
    frames = []
    for line in lines[start + 1:]:
        if line.startswith('time '):
            frames.append([])
        elif line != 'end':
            frames[-1].append(line)
    return lines[:start + 1], frames


SHIPPED_SMD = re.compile(r'"anims/([^"/]+)\.smd"')  # a $sequence of the project's own SMDs, not ../jinrai_GUN/anims/
INCLUDE = re.compile(r'^\$include\s+"([^"]+)"', re.M)


def qc_text(folder):
    """The project's .qc with its $include files, as one text."""
    texts, pending = [], [next(folder.glob('*.qc'))]
    while pending:
        path = pending.pop(0)
        text = path.read_text(encoding='ascii')
        texts.append(text)
        pending += [(folder / include).resolve() for include in INCLUDE.findall(text)]
    return '\n'.join(texts)


def shipped_slots(folder):
    """The slots the project's qc compiles from its own anims/."""
    return set(SHIPPED_SMD.findall(qc_text(folder)))


GLUED_INCLUDE = re.compile(r'^\$include\s+"\.\./(jinrai_[^/"]+)/glued\.qci"', re.M)


def family_base(folder):
    """The family base project of a variant (the gun whose glued.qci its .qc includes), or None. A variant compiles the
    base's glued clips and authors no slot of its own."""
    bases = [name for name in GLUED_INCLUDE.findall(qc_text(folder)) if name != folder.name]
    return folder.parent / bases[0] if bases else None


def read_markers(scene):
    return {marker.name: marker.frame for marker in scene.timeline_markers}


def project_rig(scene):
    """The scene's rig, failing unless it holds the project's own action and every slot of it has keys."""
    if scene.name.startswith('nsf_'):
        raise RuntimeError('Scene %s: NSF projects have no scene since the team merge; export jinrai_%s' % (
            scene.name, scene.name[4:]))
    rig_name, action_name = scene.name + '_rig', scene.name + '_animations'  # named after the project
    rig = scene.objects.get(rig_name)
    if rig is None or rig.type != 'ARMATURE':
        raise RuntimeError('Scene %s has no armature named %s' % (scene.name, rig_name))
    action = rig.animation_data.action if rig.animation_data else None
    if action is None or action.name != action_name:
        raise RuntimeError('Scene %s: rig %s has action %s but needs %s. In Blender, select the rig, open '
                           'Dope Sheet > Action Editor and pick %s, then save; or use File > Revert' % (
                               scene.name, rig_name, action.name if action else 'none', action_name, action_name))
    check_keyed(scene, action)
    return rig


def check_images():
    missing = [image.filepath for image in bpy.data.images
               if image.source == 'FILE' and not image.packed_file
               and not Path(bpy.path.abspath(image.filepath)).is_file()]
    if missing:
        raise RuntimeError('Missing preview images: ' + ', '.join(missing))


def check_keyed(scene, action):
    """Fail on a slot with no keys: Source Tools cannot export it."""
    strip = action.layers[0].strips[0] if action.layers and action.layers[0].strips else None
    for slot in action.slots:
        bag = strip.channelbag(slot) if strip else None
        if bag is None or not len(bag.fcurves):
            raise RuntimeError('Slot %s of %s has no keys. In the Action Editor pick the slot, select every bone and '
                               'press I to key it on every frame, or delete the slot' % (slot.name_display, scene.name))


def check_limits(scenes, summary=True):
    """Fail when a range-of-motion limit clamps a keyed pose: the SMD would not show what the viewport shows."""
    clamps = [rom_limits.clamp_text(scene.name, clamp) for scene in scenes for clamp in rom_limits.find_clamps(scene)]
    if clamps:
        raise RuntimeError('Range-of-motion limits clamp %d keyed poses. Fix the keys, or if the pose is meant, widen '
                           'the limit (an entry in rom_widen.json, then rom_limits.py spec and apply):\n  %s' % (
                               len(clamps), '\n  '.join(clamps)))
    if summary:
        print('ROM CHECK (range of motion)', len(scenes), 'projects, no clamped pose')


PACE_MARGIN = 1.10  # an authored slot may move a bone up to 10 % faster than any shipped non-fire clip does
PACE_FLOOR = 0.3  # u/frame or deg/frame: slower peaks are never flagged
PACE_TURN_FLOOR = 2.0  # deg/frame: a gun or gun part turning slower than this is never flagged


def turn_degrees(matrix, earlier):
    """The rotation between two bone matrices, in degrees (0 to 180: a quaternion and its negation are one turn)."""
    angle = math.degrees(matrix.to_quaternion().rotation_difference(earlier.to_quaternion()).angle)
    return min(angle, 360 - angle)


def clip_speeds(path):
    """({bone: {measure: (peak per frame, frame)}}, {bone: parent bone}) of one SMD. Measures: 'move' (world
    position, u/frame), 'shift' (local position, u/frame), 'turn' (local rotation, deg/frame) and 'spin' (world
    rotation, deg/frame)."""
    from mathutils import Matrix
    lines = path.read_text(encoding='ascii').splitlines()
    nodes = {}
    for line in lines[lines.index('nodes') + 1:lines.index('end')]:
        index, name, parent = re.match(r'(\d+) "([^"]*)" (-?\d+)', line).groups()
        nodes[index] = (name, parent)
    peaks, previous = {}, None
    for number, frame in enumerate(read_frames(path)[1]):
        world, local = {}, {}
        for line in frame:
            index, *values = line.split()
            values = list(map(float, values))
            local[index] = Matrix.Translation(values[:3]) @ Euler(values[3:]).to_matrix().to_4x4()
        for index in nodes:  # SMD lists parents before children
            parent = nodes[index][1]
            world[index] = world[parent] @ local[index] if parent in world else local[index]
        if previous:
            for index, (name, _) in nodes.items():
                speeds = {
                    'move': (world[index].to_translation() - previous[0][index].to_translation()).length,
                    'shift': (local[index].to_translation() - previous[1][index].to_translation()).length,
                    'turn': turn_degrees(local[index], previous[1][index]),
                    'spin': turn_degrees(world[index], previous[0][index]),
                }
                bone = peaks.setdefault(name, {})
                for measure, speed in speeds.items():
                    if speed > bone.get(measure, (0.0, 0))[0]:
                        bone[measure] = speed, number
        previous = world, local
    return peaks, {name: nodes[parent][0] if parent in nodes else None for name, parent in nodes.values()}


def skin_bones(folder):
    """The bones that move vertices of the project's reference.smd. The others (Dummy01, Muzzle, Eject, ...) are
    never seen: the pace check skips them."""
    lines = (folder / 'reference.smd').read_text(encoding='ascii').splitlines()
    names = dict(re.match(r'\s*(\d+) "([^"]*)"', line).groups()
                 for line in lines[lines.index('nodes') + 1:lines.index('end')])
    used = set()
    for line in lines[lines.index('triangles') + 1:]:
        values = line.split()
        if len(values) == 9:  # no links: the vertex follows its parent bone
            used.add(values[0])
        elif len(values) > 9:
            used.update(values[10 + 2 * link] for link in range(int(values[9])) if float(values[11 + 2 * link]) > 0)
    return {names[index] for index in used}


def pace_measures(bone, parent, seen):
    """(role, [(measure, unit, floor)]) judged for a bone of the set seen (skin_bones). The hands and forearms go by
    world speed and the fingers by their local turn. The gun goes by world speed and world turn. A part on the gun (a
    bolt handle, a parked magazine) goes by its motion on the gun: the gun carrying it is judged itself."""
    if bone not in seen:
        return 'unseen', []
    if bone.startswith(rom_limits.ARM_PREFIX):
        if 'hand' in bone or 'forearm' in bone:
            return 'arm', [('move', 'u/f', PACE_FLOOR)]
        return 'finger', [('turn', 'deg/f local', PACE_FLOOR)]
    if parent not in seen or parent.startswith(rom_limits.ARM_PREFIX):  # the gun, held by the hand or the root
        return 'gun', [('move', 'u/f', PACE_FLOOR), ('spin', 'deg/f world', PACE_TURN_FLOOR)]
    return 'gun part', [('shift', 'u/f on the gun', PACE_FLOOR), ('turn', 'deg/f on the gun', PACE_TURN_FLOOR)]


def check_pace(folder, authored, edited=None, touched=()):
    """Warn when an authored or edited shipped slot moves a bone faster than every shipped non-fire, non-melee clip of
    the project. The yardstick holds the old clip of an edited slot, so its own old speed is not a warning.
    edited maps a slot to the bytes of its SMD before the edit. A warning does not fail the export: compare the
    motion with the shipped clip it imitates. A slot in touched (written differently by this run) always prints a
    result line, so silence never means "not checked"."""
    anims = folder / 'anims'
    edited = edited or {}
    envelope = {}
    for slot in sorted(shipped_slots(folder)):
        if slot.startswith(('fire', 'melee')) or not (anims / (slot + '.smd')).is_file():
            continue  # recoil and melee are not hand-paced motion
        with tempfile.TemporaryDirectory() as scratch:
            clip = anims / (slot + '.smd')
            if slot in edited:
                clip = Path(scratch) / (slot + '.smd')
                clip.write_bytes(edited[slot])
            speeds = clip_speeds(clip)[0]
        for bone, peaks in speeds.items():
            limit = envelope.setdefault(bone, {})
            for measure, (speed, frame) in peaks.items():
                if speed > limit.get(measure, (0.0, ''))[0]:
                    limit[measure] = speed, slot
    warned, seen = 0, skin_bones(folder)
    for slot in [*authored, *edited]:
        peaks_of, parents = clip_speeds(anims / (slot + '.smd'))
        found = []  # (excess over the shipped peak, bone, frame, line)
        for bone, peaks in peaks_of.items():
            role, measures = pace_measures(bone, parents[bone], seen)
            for measure, unit, floor in measures:
                peak, frame = peaks.get(measure, (0.0, 0))
                limit, source = envelope.get(bone, {}).get(measure, (0.0, 'none'))
                if peak <= floor or peak <= PACE_MARGIN * max(limit, floor):
                    continue
                excess = round(100 * (peak / max(limit, floor) - 1))
                found.append((excess, bone, frame, '%s "%s" f%d-%d: %.2f %s, shipped peak %.2f in %s (+%d %%)' % (
                    role, bone, frame - 1, frame, peak, unit, limit, source, excess)))
        if not found:
            line = 'PACE ok %s slot %s%s: no bone moves faster than the shipped clips' % (
                folder.name, slot, ' (edited shipped slot)' if slot in edited else '')
            if slot in touched or slot in edited:
                print(line)
            else:
                detail(line)
            continue
        warned += 1
        worst = max(found)
        bones = {bone for _, bone, _, _ in found}
        first, last = min(frame for _, _, frame, _ in found) - 1, max(frame for _, _, frame, _ in found)
        length = sum(1 for line in (anims / (slot + '.smd')).read_text(encoding='ascii').splitlines()
                     if line.startswith('time '))
        advice = ('your last frames jump: spread the move over more frames' if last >= length - 2 else
                  'spread the move over more frames if it reads too fast')
        print('PACE WARN %s slot %s%s f%d-%d: %d %s faster than the shipped clips (worst "%s" +%d %%); %s%s' % (
            folder.name, slot, ' (edited shipped slot)' if slot in edited else '', first, last, len(bones),
            'bone' if len(bones) == 1 else 'bones', worst[1], worst[0], advice,
            '' if VERBOSE else '; --verbose lists each bone'))
        for _, _, _, line in sorted(found, reverse=True) if VERBOSE else ():
            print('  ' + line)
    if warned:
        print('PACE', folder.name, len(authored) + len(edited), 'slots,', warned, 'with warnings')
    else:
        detail('PACE %s %d slots, 0 warnings' % (folder.name, len(authored) + len(edited)))


SHIPPED_TOLERANCE = 2e-6  # Blender's float round-off in the printed SMD digits (the Tachi drift is 1e-6)
EDIT_SHIPPED = '--edit-shipped'
MAX_RANGES = 4  # frame ranges named in a SHIPPED CHANGED line
# the command a failed shipped-slot check names; build_all_viewmodels.py replaces it with its own
RERUN = 'blender --background --python-exit-code 1 --python export_viewmodels.py -- {project} ' + EDIT_SHIPPED


def smd_frames(text):
    """({bone index: name}, [(time, [bone lines])] for each frame) of an SMD text."""
    frames = []
    for line in text.splitlines():
        if line.startswith('time '):
            frames.append((line[5:], []))
        elif frames and line != 'end':
            frames[-1][1].append(line)
    return dict(re.findall(r'^(\d+) "([^"]*)"', text, re.M)), frames


def frame_ranges(times):
    """'12-40, 44' for a list of frame numbers (at most four ranges, then '...')."""
    numbers = sorted(int(time) for time in times)
    ranges = []
    for number in numbers:
        if ranges and number == ranges[-1][1] + 1:
            ranges[-1][1] = number
        else:
            ranges.append([number, number])
    text = ', '.join('%d-%d' % (a, b) if b > a else str(a) for a, b in ranges[:MAX_RANGES])
    return text + (', ...' if len(ranges) > MAX_RANGES else '')


def smd_change(old, new):
    """None when two SMD texts hold the same poses within SHIPPED_TOLERANCE, else what differs, in animator terms:
    the length, the frames whose keys differ, and the biggest move and turn."""
    names, old_frames = smd_frames(old)
    new_frames = smd_frames(new)[1]
    notes = []
    if len(old_frames) != len(new_frames):
        notes.append('length %d -> %d frames' % (len(old_frames), len(new_frames)))
    differ, bones = [], set()
    biggest = {'moves': (0.0, '', ''), 'turns': (0.0, '', '')}
    for (time, a), (_, b) in zip(old_frames, new_frames):
        frame_differs = len(a) != len(b)
        for x, y in zip(a, b):
            if x == y:
                continue
            x, y = x.split(), y.split()
            try:
                gaps = [abs(float(i) - float(j)) for i, j in zip(x[1:], y[1:])]
            except ValueError:
                gaps = []
            if len(x) != len(y) or x[0] != y[0] or not gaps or max(gaps) > SHIPPED_TOLERANCE:
                frame_differs = True
                bones.add(names.get(x[0], x[0]))
                for kind, gap in (('moves', max(gaps[:3], default=0.0)),
                                  ('turns', math.degrees(max(gaps[3:], default=0.0)))):
                    if gap > biggest[kind][0]:
                        biggest[kind] = gap, names.get(x[0], x[0]), time
        if frame_differs:
            differ.append(time)
    if differ:
        notes.append('keys differ on %s %s' % ('frame' if len(differ) == 1 else 'frames', frame_ranges(differ)) + (
            ' (compared over the first %d frames)' % min(len(old_frames), len(new_frames))
            if len(old_frames) != len(new_frames) else ''))
        notes.append('%d %s changed' % (len(bones), 'bone' if len(bones) == 1 else 'bones'))
        for kind, unit in (('moves', 'units'), ('turns', 'degrees')):
            gap, bone, time = biggest[kind]
            if gap > SHIPPED_TOLERANCE:
                notes.append('biggest %s: %.3g %s ("%s", frame %s)' % (kind[:-1], gap, unit, bone, time))
        if len(differ) > 1:
            notes.append('a retime shifts poses in time, so large moves and turns are normal; judge by the length '
                         'and the frames')
    return '; '.join(notes) if notes else None


def guard_shipped(folder, before, allow):
    """Keep the shipped SMDs original: restore round-off-only rewrites byte for byte, and fail on a real change
    unless the export was run with --edit-shipped. Return {changed SMD: its old bytes} (allowed changes only)."""
    changed = {}
    for path, old in before.items():
        new = path.read_bytes()
        if new == old:
            continue
        change = smd_change(old.decode('ascii'), new.decode('ascii'))
        if change is None:
            path.write_bytes(old)
            detail('KEPT %s/anims/%s (round-off only: the old file was put back)' % (folder.name, path.name))
            continue
        changed[path] = old, change
    if not changed:
        return {}
    if allow:
        for path, (_, change) in changed.items():
            print('SHIPPED CHANGED %s/anims/%s: %s' % (folder.name, path.name, change))
        return {path: old for path, (old, _) in changed.items()}
    for path, (old, _) in changed.items():
        path.write_bytes(old)
    raise RuntimeError('Shipped slots of %s changed: %s. Shipped slots stay the original clip; the SMDs were put '
                       'back. Undo the edit in Blender (Ctrl+Z, or delete the keys) and save. If the change is '
                       'meant, run this again with %s; both teams then get the edited clip' % (
                           folder.name, '; '.join('%s: %s' % (path.stem, change)
                                                 for path, (_, change) in changed.items()),
                           RERUN.format(gun=folder.name.partition('_')[2], project=folder.name)))


def nsf_project(folder):
    """The NSF project folder of a Jinrai project, or None. It has no scene: it compiles from its own shipped SMDs."""
    partner = folder.parent / ('nsf_' + folder.name.partition('_')[2])
    return partner if folder.name.startswith('jinrai_') and partner.is_dir() else None


def copy_shipped(folder, changed):
    """Copy the shipped SMDs an --edit-shipped export changed into the NSF project, where its .qc compiles them."""
    partner = nsf_project(folder)
    if partner is None:
        return
    compiled = shipped_slots(partner)
    for path in changed:
        if path.stem in compiled:
            remember(partner / 'anims' / path.name)
            (partner / 'anims' / path.name).write_bytes(path.read_bytes())
            print('SHIPPED CHANGED %s/anims/%s (copied from %s)' % (partner.name, path.name, folder.name))


def open_scenes(path, keep=None):
    """Open the source file; with keep, drop the other scenes so Source Tools exports the kept one."""
    with quiet():
        bpy.ops.wm.open_mainfile(filepath=str(path))
        bpy.ops.preferences.addon_enable(module='io_scene_valvesource')
    if keep is None:
        return bpy.data.scenes
    for scene in list(bpy.data.scenes):
        if scene.name != keep:
            bpy.data.scenes.remove(scene)
    return bpy.context.scene


def export_project(folder, scene, allow_shipped=False, markers=None):
    if scene.render.fps != FPS or scene.render.fps_base != 1:
        raise RuntimeError('Scene %s must play at %d fps' % (scene.name, FPS))
    reference = folder / 'reference.smd'
    reference_bytes = reference.read_bytes()
    armature = project_rig(scene)
    rom_limits.set_mute(scene, True)  # this copy of the file is never saved
    base = family_base(folder)
    if base:
        action, keep = armature.animation_data.action, shipped_slots(folder)
        for slot in [slot for slot in action.slots if slot.name_display not in keep]:
            print('FAMILY WARN %s has its own slot %s, which is not exported: %s authors the family\'s new slots. '
                  'Delete the slot' % (scene.name, slot.name_display, base.name))
            action.slots.remove(slot)  # this copy of the file is never saved
        if armature.animation_data.action_slot is None:
            armature.animation_data.action_slot = action.slots[0]
    expected = [folder / 'anims' / (slot.name_display + '.smd')
                for slot in armature.animation_data.action.slots]
    previous = {path: path.stat().st_mtime_ns if path.exists() else None
                for path in expected}
    for path in expected:
        remember(path)
    before = {path: path.read_bytes() for path in (folder / 'anims' / (slot + '.smd') for slot in shipped_slots(folder))
              if path.is_file()}
    name = scene.name
    with quiet():
        result = bpy.ops.export_scene.smd(export_scene=True)
        scene = bpy.data.scenes[name]  # the export replaces the scene's Python object
        if result != {'FINISHED'}:
            raise RuntimeError('Source Tools export failed: ' + str(result))
        if any(not path.is_file() or path.stat().st_mtime_ns == previous[path]
               for path in expected):
            raise RuntimeError('Source Tools did not freshly export every expected SMD: see its lines above')
    if reference.read_bytes() != reference_bytes:
        raise RuntimeError('The preview mesh must not overwrite reference.smd')
    changed = guard_shipped(folder, before, allow_shipped)  # {changed SMD: its old bytes}
    moved = [path.name for path in expected if file_state(path) == 'CHANGED']
    print('EXPORTED %s %d animation SMD files, %s' % (
        scene.name, len(expected), '%d CHANGED (%s)' % (len(moved), ', '.join(moved)) if moved else 'UNCHANGED'))
    copy_shipped(folder, changed)
    if base:
        detail('FAMILY %s compiles the glued clips of %s: no action needed' % (scene.name, base.name))
        if glue:
            glue.after_variant(folder, base, read_markers(scene), markers[base.name])
        return
    if glue:
        glue.after_export(folder, scene)
    shipped = shipped_slots(folder)
    check_pace(folder, [path.stem for path in expected if path.stem not in shipped],
               {path.stem: old for path, old in changed.items()},
               {path.stem for path in expected if file_state(path) == 'CHANGED'})


if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    projects = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    allow_shipped = EDIT_SHIPPED in projects
    projects = [project for project in projects if project not in (EDIT_SHIPPED, '--verbose')]
    if not projects:
        raise RuntimeError('List the projects to export after --')
    try:
        found = open_scenes(root / SOURCE)
        merged = [project for project in projects if project.startswith('nsf_')]
        if merged:
            raise RuntimeError('%s: an NSF project has no scene; it compiles from its shipped SMDs and the Jinrai glued '
                               'clips. Export %s' % (', '.join(merged), ', '.join('jinrai_' + p[4:] for p in merged)))
        unknown = [project for project in projects if project not in found or not (root / project).is_dir()]
        if unknown:
            raise RuntimeError('No scene and folder named ' + ', '.join(unknown))
        variants = [path.name for path in sorted(root.glob('jinrai_*')) if path.name not in projects and
                    next(path.glob('*.qc'), None) and family_base(path) and family_base(path).name in projects]
        if variants:
            print('FAMILY also exporting', ', '.join(variants), '(their markers are checked against the base phases file)')
            projects += variants
        for project in projects:
            project_rig(found[project])
        check_images()
        check_limits([found[project] for project in projects])
        markers = {scene.name: read_markers(scene) for scene in found}
        for project in projects:
            export_project(root / project, open_scenes(root / SOURCE, keep=project), allow_shipped, markers)
        print_summary()
    except Exception as problem:
        discard_new()
        print('EXPORT FAILED:', problem if isinstance(problem, RuntimeError)
              else '%s: %s' % (type(problem).__name__, problem))
        sys.exit(1)
