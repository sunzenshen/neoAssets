"""Glued clips and reload phase times for export_viewmodels.py, which runs this module's hooks when it is present.

An optional composites.txt in a project folder joins exported animations into one more SMD per line:
OUTPUT PART [PART ...] [blend=N], where PART is SLOT, SLOT:FIRST-LAST (inclusive frames; an empty LAST means
the end) or SLOT@STEP-LAST (from the frame after timeline marker SLOT:STEP.join, else SLOT:STEP). FIRST and LAST
may also name a marker STEP.KEY of the slot, meaning its frame (reload:0-2_load.exit). Across a join,
the last N frames (default 3) of the previous part are eased onto the pose the next part continues from.
Timeline markers time the rows of neo/scripts/weapon_GUN_reload_phases.txt (GUN: the folder name after its team
prefix): the step marker SLOT:STEP gives the step's "ammo" time, SLOT:STEP.KEY (KEY sound, sound2, ...) the others.
The export rewrites each time there, shifted into composites.
The NSF project (no scene) compiles its glued clips from the Jinrai SMDs: its .qc includes ../jinrai_GUN/glued.qci.
A sound entry weapon_GUN.KEY plays sound/weapons/GUN/GUN_KEY.wav (a convention; the sound script is not read).
A row's "resume" key names the composite that resumes the reload interrupted after that step; the composite must
join the row's sequence after that step (part SEQUENCE@STEP...), or, in a composite row, the part the step's marker
came from. A resume lists only the steps after STEP: it never replays an earlier step's sound.
A sequence's ammo times come before its last frame, and its sounds finish playing by then: the gun can fire there.
A family variant (a gun whose .qc includes another gun's ../jinrai_BASE/glued.qci, such as the ZR68-S with the ZR68C)
compiles the base's glued clips and uses the base's phases file. Its markers (its shipped reload's step markers)
override the base's; the export fails if that moves a join or changes a time in the base's file. A variant with
a phases file of its own (the ZR68-S) has it filled from the base's composites.txt and those merged markers; a FAMILY
NOTE says when a marker that moved in the base's file is also a marker of the variant, at another frame.
"""
from typing import NamedTuple
import math
import re
import wave

from mathutils import Euler, Quaternion

import export_viewmodels as export

RESULT_LINES = ('SEAM', 'READY')  # the panel's Export gun shows these lines too


def check_glued_include(folder):
    """Warn when a team .qc of a gun with glued.qci does not include it: the glued clips would never compile."""
    if not (folder / 'glued.qci').is_file():
        return
    gun = folder.name.partition('_')[2]
    include = '$include "../jinrai_%s/glued.qci"' % gun
    for team in ('jinrai_', 'nsf_'):
        for qc in sorted((folder.parent / (team + gun)).glob('*.qc')):
            if include not in qc.read_text(encoding='ascii'):
                print('GLUED WARN %s/%s does not include glued.qci, so the glued clips are never compiled: add the '
                      'line %s at its end' % (qc.parent.name, qc.name, include))


def after_export(folder, scene):
    """Write the glued clips and the phases file."""
    check_glued_include(folder)
    fill_phases(folder, *write_composites(folder, export.read_markers(scene)))


def after_variant(folder, base, markers, base_markers):
    """Fill a family variant's own phases file from its base's glued clips, or check the base's file against them."""
    fill_phases(folder, *variant_times(folder, base, markers, base_markers), base=base)
    note_own_markers(folder, base, markers, base_markers)


def phases_file(folder):
    return folder.parents[2] / 'scripts' / ('weapon_%s_reload_phases.txt' % folder.name.partition('_')[2])


def moved_markers(path):
    """The step part of the markers (such as 2_load.sound) whose time changed in this run, in any sequence of the
    phases file: a clip made of slots has the time of its source slot's marker."""
    old = read_phases(export.BEFORE[path].decode('ascii'))
    moved = set()
    for sequence, steps in read_phases(path.read_text(encoding='ascii')).items():
        for step, row in steps.items():
            for key in filter(TIME_KEY.fullmatch, row):
                was = old.get(sequence, {}).get(step, {}).get(key)
                if was is not None and was.value != row[key].value:
                    moved.add(step if key == 'ammo' else step + '.' + key)
    return moved


def note_own_markers(folder, base, markers, base_markers):
    """Say when a marker the base moved in this run also exists in a variant with a phases file of its own, at another
    frame: nothing moves the variant's time."""
    if not phases_file(folder).is_file() or phases_file(base) not in export.BEFORE \
            or export.file_state(phases_file(base)) == 'UNCHANGED' or export.BEFORE[phases_file(base)] is None:
        return
    moved = moved_markers(phases_file(base))
    own, parent = folder.name.partition('_')[2], base.name.partition('_')[2]
    apart = ['%s: %s marker is at f%d, %s marker now at f%d' % (name, own, markers[name], parent, base_markers[name])
             for name in sorted(markers.keys() & base_markers.keys()) if markers[name] != base_markers[name]
             and name.partition(':')[2] in moved]
    if apart:
        print('FAMILY NOTE %s keeps its own phases file and markers, so the change of %s did not move it (%s). Move '
              'its markers too if the motion should match' % (folder.name, base.name, '; '.join(apart[:4])))


SOUND_LEAD = 0.02  # neo starts a reload sound piece this long before its time (RELOAD_SOUND_LEAD)
EXACT = 1e-4  # below the SMD print precision: the poses match, nothing is eased
TIME_KEY = re.compile(r'ammo|sound\d*')  # the phases keys the markers set; "sound_name" is not one
WAV_PATH = 'sound/weapons/{gun}/{gun}_{key}.wav'  # for sound entry weapon_GUN.KEY
SEAM_LIMIT_UNITS, SEAM_LIMIT_DEGREES = 0.5, 2.0  # eased over 3 frames: less than the reload moves per frame


def pose(line):
    bone, *values = line.split()
    values = list(map(float, values))
    return bone, values[:3], Euler(values[3:])


def ease_seam(output, joined, target, count, where):
    """Spread the gap to the target pose over the last frames; fail on a gap no short ease can hide. where names the
    two poses (see seam_place). Return the SEAM line."""
    distance = angle = 0.0
    count = min(count, len(joined))
    for index, goal in enumerate(target):
        bone, position, rotation = pose(joined[-1][index])
        _, goal_position, goal_rotation = pose(goal)
        move = [g - p for g, p in zip(goal_position, position)]
        turn = goal_rotation.to_quaternion() @ rotation.to_quaternion().inverted()
        distance = max(distance, math.dist(position, goal_position))
        angle = max(angle, math.degrees(turn.angle))
        if max(map(abs, move)) < EXACT and turn.angle < EXACT:
            continue
        for step in range(1, count + 1):
            frame, weight = joined[step - count - 1], step / count
            _, at, spin = pose(frame[index])
            eased_at = [a + weight * m for a, m in zip(at, move)]
            eased_turn = Quaternion().slerp(turn, weight)
            eased_spin = (eased_turn @ spin.to_quaternion()).to_euler('XYZ', spin)
            values = eased_at + list(eased_spin)
            frame[index] = bone + '  ' + ' '.join('%.6f' % value for value in values)
    text = '%s seam gap %.4f u, %.3f deg (blend %d frames)' % (output, distance, angle, count)
    if distance > SEAM_LIMIT_UNITS or angle > SEAM_LIMIT_DEGREES:
        raise RuntimeError('SEAM TOO FAR %s (limit %g u / %g deg): %s' % (
            text, SEAM_LIMIT_UNITS, SEAM_LIMIT_DEGREES, where))
    return 'SEAM %s: ok, limit %g u / %g deg' % (text, SEAM_LIMIT_UNITS, SEAM_LIMIT_DEGREES)


def seam_place(previous, slot, first, marker):
    """The fix for a seam that is too far: the last frame of the previous part must take the pose the next part
    continues from (the marked frame of its slot)."""
    marked = 'frame %d of %s%s' % (first - 1, slot, ' (marker %s)' % marker if marker else '')
    return ('in Blender, copy the keys of %s onto the last frame (frame %d) of slot %s, key every bone, save and '
            'export again' % (marked, previous[1], previous[0]))


def marker_frame(markers, slot, value, part):
    """A range end as written: a frame number, empty, or a marker STEP.KEY of the slot (its frame)."""
    if not value or value.isdigit():
        return value
    if slot + ':' + value not in markers:
        raise RuntimeError('No timeline marker %s:%s for %s' % (slot, value, part))
    return str(markers[slot + ':' + value])


def write_composites(folder, markers, write=True, layout=None):
    """Write the composites; return the marker frames per sequence, each composite's SLOT@STEP joins, and the
    exported slot each composite marker came from. With write=False, only return them. layout, a list, gets each
    part's frame range."""
    composites = folder / 'composites.txt'
    times, joins, sources = {}, {}, {}
    for name, frame in markers.items():
        slot, _, key = name.partition(':')
        if key:
            times.setdefault(slot, {})[key] = frame
    if not composites.is_file():
        return times, joins, sources
    for line in composites.read_text(encoding='ascii').splitlines():
        if not line.strip():
            continue
        output, *parts = line.split()
        count = int(parts.pop()[6:]) if parts[-1].startswith('blend=') else 3
        header, joined, seams, previous = None, [], [], None
        for part in parts:
            slot, mark, span = re.match(r'(\w+)([:@]?)(.*)', part).groups()
            part_path = folder / 'anims' / (slot + '.smd')
            if not part_path.is_file():
                raise RuntimeError('%s in composites.txt names %s, which is no slot or earlier composite of %s. For a new '
                                   'clip: add the slot %s in Blender and key it (README, Add a resume clip, step 1). The '
                                   'text files you edited stay: git status lists them' % (
                                       part, slot, folder.name, slot))
            marker = None
            if mark == '@':
                step, _, last = span.partition('-')
                joins.setdefault(output, set()).add((slot, step))
                marker = slot + ':' + step + ('.join' if slot + ':' + step + '.join' in markers else '')
                join = markers.get(marker)
                if join is None:
                    raise RuntimeError('No timeline marker %s:%s for %s' % (slot, step, part))
                span = '%d-%s' % (join + 1, last)
            part_header, frames = export.read_frames(part_path)
            if header is not None and part_header != header:
                raise RuntimeError('Composite parts have different nodes: ' + part)
            header = part_header
            first, last = (marker_frame(markers, slot, value, part) for value in span.partition('-')[::2])
            first, last = int(first or 0), int(last) if last else len(frames) - 1
            if layout is not None:
                layout.append((output, part, first, last))
            if write and joined and first > 0 and count > 0:
                seams.append(ease_seam(output, joined, frames[first - 1], count, seam_place(previous, slot, first, marker)))
            for key, frame in times.get(slot, {}).items():
                if first <= frame <= last:
                    times.setdefault(output, {})[key] = len(joined) + frame - first
                    sources.setdefault(output, {})[key] = sources.get(slot, {}).get(key, slot)
            joined += frames[first:last + 1]
            previous = slot, last
        if not write:
            continue
        body = [text for time, frame in enumerate(joined) for text in ['time %d' % time] + frame]
        target = folder / 'anims' / (output + '.smd')
        export.remember(target)
        target.write_text('\n'.join(header + body + ['end']) + '\n', encoding='ascii', newline='\n')
        state = export.file_state(target)
        if state == 'CHANGED' or export.VERBOSE:
            for seam in seams:
                print(seam)
            print('COMPOSED', output, len(joined), 'frames', state + describe_change(target, len(joined)))
    return times, joins, sources


def describe_change(path, frames):
    """What differs in a rewritten composite: ' (new file)', ' (N -> M frames)' or ' (poses changed)'; '' if unchanged."""
    old = export.BEFORE[path]
    if old is None:
        return ' (new file)'
    if export.file_state(path) == 'UNCHANGED':
        return ''
    old_frames = old.decode('ascii').count('\ntime ') + old.decode('ascii').startswith('time ')
    return ' (%d -> %d frames)' % (old_frames, frames) if old_frames != frames else ' (poses changed)'


def sound_wav(path, name):
    """The wav of sound entry name (weapon_GUN.KEY), by the naming convention; path is a file of neo/scripts/."""
    gun, _, key = name.partition('_')[2].partition('.')
    return path.parents[1] / WAV_PATH.format(gun=gun, key=key)


def sound_end(path, name, at):
    """When the sound entry name (weapon_GUN.KEY) started for time at stops playing, or None without a wav."""
    wav = sound_wav(path, name)
    if not wav.is_file():
        return None
    with wave.open(str(wav)) as clip:
        return at - SOUND_LEAD + clip.getnframes() / clip.getframerate()


class Entry(NamedTuple):
    """A KeyValues value: a string (with its character span in the text) or a block (a dict of entries)."""
    value: object
    span: tuple = None


KEYVALUES_TOKEN = re.compile(r'//[^\n]*|"([^"]*)"|([{}])')


def read_keyvalues(text):
    """The top-level entries of a KeyValues text as {key: Entry}; // comments are skipped."""
    tokens = [match for match in KEYVALUES_TOKEN.finditer(text) if match[0][0] != '/']

    def read_block(position):
        entries = {}
        while position < len(tokens):
            key, value = tokens[position], tokens[position + 1] if position + 1 < len(tokens) else None
            if key[0] == '}':
                return entries, position + 1
            if key[1] is None or value is None:
                raise RuntimeError('Malformed KeyValues text near character %d' % key.start())
            if value[0] == '{':
                block, position = read_block(position + 2)
                entries[key[1]] = Entry(block)
            else:
                entries[key[1]] = Entry(value[1], value.span(1))
                position += 2
        return entries, position

    return read_block(0)[0]


def read_phases(text):
    """The ReloadPhases block as {sequence: {step: {key: Entry}}}."""
    phases = read_keyvalues(text)['WeaponData'].value['ReloadPhases'].value
    return {sequence: {step: row.value for step, row in steps.value.items()} for sequence, steps in phases.items()}


def check_ready(folders, path, text, resumes=()):
    """Fail when a sound of a sequence plays past the sequence's last frame, where the gun can fire. The sequence's SMD
    is the first found in the folders' anims/. A missing wav fails, except in a resume clip (warn_missing_rows
    warned about it)."""
    for sequence, steps in read_phases(text).items():
        sounds = 0
        smd = next(smd for smd in (folder / 'anims' / (sequence + '.smd') for folder in folders) if smd.is_file())
        ready = (len(export.read_frames(smd)[1]) - 1) / export.FPS
        for row in steps.values():
            if 'ammo' in row and float(row['ammo'].value) >= ready - 1e-6:
                raise RuntimeError('%s ends at %.3f s, not after an ammo time %s s' % (sequence, ready, row['ammo'].value))
        for row in steps.values():
            for key in filter(re.compile(r'sound\d*').fullmatch, row):
                at, name = row[key].value, row[key + '_name'].value
                end = sound_end(path, name, float(at))
                if end is None:
                    if sequence in resumes:
                        continue
                    raise RuntimeError('SOUND MISSING %s row sound_name %s has no wav at %s: add the wav (see "Sound '
                                       'pieces" in the README) or delete the sound rows' % (
                                           sequence, name, sound_wav(path, name).relative_to(path.parents[1])))
                if ready < end - 1e-6:
                    raise RuntimeError('READY: %s ends at %.3f s, before the sound %s ends at %.3f s (the gun could fire '
                                       'while it plays): lengthen the slot or move the sound marker earlier' % (
                                           sequence, ready, name, end))
                sounds += 1
        export.detail('READY %s ok (%d sounds)' % (sequence, sounds))


def step_order(step):
    """The order of a reload step, from its name (1_unload -> 1)."""
    return int(step.partition('_')[0])


def check_resume_rows(phases, joins, sources):
    """A row's "resume" names a composite that joins the row's sequence, or the part its step came from, after the
    step; a resume lists only later steps."""
    for sequence, steps in phases.items():
        for step, row in steps.items():
            if 'resume' not in row:
                continue
            resume = row['resume'].value
            source = sources.get(sequence, {}).get(step, sequence)
            if not {(sequence, step), (source, step)} & joins.get(resume, set()):
                raise RuntimeError('%s row %s: %s is no composite with a part %s@%s in composites.txt' % (
                    sequence, step, resume, source, step))
            for later in phases.get(resume, {}):
                if step_order(later) <= step_order(step):
                    raise RuntimeError('%s lists step %s: a resume after %s plays only later steps' % (resume, later, step))


def resume_clips(phases):
    """The clips named by a "resume" key."""
    return {row['resume'].value for steps in phases.values() for row in steps.values() if 'resume' in row}


STEP_MARKER = re.compile(r'\d+_\w+')  # a step marker SLOT:STEP, without a .KEY


def warn_missing_rows(path, phases, times, sources):
    """Warn about a step marker of a slot with no row in the phases file, and about a resume clip with no sound rows.
    A row in the table of a composite that carries the marker counts: the last step of reload is timed that way."""
    for sequence in sorted(set(times) - set(sources)):
        for step in sorted(filter(STEP_MARKER.fullmatch, times[sequence])):
            if not any(step in phases.get(name, {}) for name in sources if sources[name].get(step) == sequence) \
                    and step not in phases.get(sequence, {}):
                print('PHASES WARN marker %s:%s has no row in %s: add a "%s" row to the "%s" table, or delete the '
                      'marker' % (sequence, step, path.name, step, sequence))
    for resume in sorted(resume_clips(phases)):
        if not any(re.fullmatch(r'sound\d*', key) for row in phases.get(resume, {}).values() for key in row):
            print('RESUME WARN %s: the resume clip %s has no sound rows, so it plays silent: add "sound" and '
                  '"sound_name" to its rows (see "Sound pieces" in the README for the wav files)' % (path.name, resume))
        for step, row in phases.get(resume, {}).items():
            for key in filter(re.compile(r'sound\d*_name').fullmatch, row):
                wav = sound_wav(path, row[key].value)
                if not wav.is_file():
                    print('RESUME WARN %s: %s row %s %s %s has no wav at %s: the clip plays silent. Add the wav '
                          '(see "Sound pieces" in the README; a developer must add the sound script entry)' % (
                              path.name, resume, step, key, row[key].value, wav.relative_to(path.parents[1])))


def fill_phases(folder, times, joins, sources, base=None):
    """Set every ammo/sound time in the weapon's ReloadPhases file from the markers. A family variant's glued clips
    are in its base's anims/. A variant without a file of its own checks the base's file instead of writing it."""
    path = phases_file(folder)
    shared = base and not path.is_file()
    if shared:
        path = path.with_name('weapon_%s_reload_phases.txt' % base.name.partition('_')[2])
    if not path.is_file():
        return
    text = path.read_text(encoding='ascii')
    changes = []
    phases = read_phases(text)
    check_resume_rows(phases, joins, sources)
    if not shared:
        warn_missing_rows(path, phases, times, sources)
    old_times = {}
    for sequence, steps in phases.items():
        for step, row in steps.items():
            for key in filter(TIME_KEY.fullmatch, row):
                marker = step if key == 'ammo' else step + '.' + key
                frame = times.get(sequence, {}).get(marker)
                if frame is None:
                    raise RuntimeError('No timeline marker %s:%s for %s' % (sequence, marker, path.name))
                changes.append((row[key].span, '%.3f' % (frame / export.FPS)))
                old_times[row[key].span] = '%s %s %s' % (sequence, step, key), row[key].value
    for (start, end), seconds in sorted(changes, reverse=True):
        text = text[:start] + seconds + text[end:]
    check_ready([folder] + ([base] if base else []), path, text, resume_clips(phases))
    if shared:
        if text != path.read_text(encoding='ascii'):
            raise RuntimeError('%s: variant markers give other times than %s: give the variant its own phases file' % (
                folder.name, path.name))
        return
    export.remember(path)
    path.write_text(text, encoding='ascii', newline='\n')
    state = export.file_state(path)
    if state == 'UNCHANGED' and not export.VERBOSE:
        return
    print('PHASES', path.name, state + (' (times in seconds)' if state == 'CHANGED' else ''))
    for (start, end), seconds in sorted(changes):
        label, old = old_times[start, end]
        if old != seconds:
            print('  %s: %s -> %s' % (label, old, seconds))
    if export.VERBOSE:
        print(text)


def variant_times(folder, base, markers, base_markers):
    """The phases inputs of a variant: the base's composites with the base's markers, overridden by the variant's own
    markers. Fail when that moves a join or range, since the glued clips were built at the base's frames."""
    merged = dict(base_markers, **markers)
    base_layout, layout = [], []
    write_composites(base, base_markers, write=False, layout=base_layout)
    result = write_composites(base, merged, write=False, layout=layout)
    for expected, got in zip(base_layout, layout):
        if expected != got:
            raise RuntimeError('%s: marker of %s puts %s at frames %d-%d, but the shared clip %s of %s uses %d-%d. Move '
                               'the marker to match the family base' % (
                                   folder.name, got[1], got[0], got[2], got[3], got[0], base.name, expected[2], expected[3]))
    return result
