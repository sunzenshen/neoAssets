# Weapon model sources

The Tachi viewmodels are the first weapons maintained under these conventions, followed by the MilSO.
Expect the folder layout, scripts and steps here to change as more weapons are added.

## First 10 minutes

Setup is the hard part; do it once. Then:

1. Install the tools: Setup, steps 1-6.
2. `PYTHON build_all_viewmodels.py --dry-run`: the first lines name your Python, the compiler and the game folder.
   Fix any line that names a problem. `PYTHON` is the Python of Setup, step 5 (Terms, below, explains the other words), for example `~/.local/venvs/bpy/bin/python`.
3. `PYTHON build_all_viewmodels.py --export-only tachi`: it prints `Nothing changed`, then `Finished export for 1 gun`.
4. `git status`: it lists nothing.
5. To drop a trial: run the `To go back` lines the export printed; they name only the files it wrote.
   `git checkout -- viewmodels.blend` drops edits to the `.blend`.

The text block `README_ANIMATOR` inside `viewmodels.blend` is older; this README wins. The `.blend` is not edited for it.

## Terms

A glossary: look a word up when you meet it. A run prints `Python: PATH, bpy VERSION` first. `no bpy (blender found
on PATH)` works too: the export then runs in Blender. `no bpy` alone means this Python cannot export.

| term | meaning |
| :-- | :-- |
| `PYTHON` | the Python that runs the build scripts: one that has `bpy`, or any Python 3.8 or newer with `blender` on PATH (Setup, step 5). |
| viewmodel | the first-person model of a gun with its arms. |
| team | Jinrai or NSF. Each gun has one viewmodel for each team. |
| scene | a Blender scene: one gun's workspace in `viewmodels.blend`, called `jinrai_GUN`. A scene is a project. |
| project | one gun's scene and its folder, such as `jinrai_tachi`. |
| sequence | one animation the game plays, such as `reload`. One SMD file in `anims/`, one `$sequence` line in the `.qc`. |
| slot | one animation inside the single Blender action of a project. One slot becomes one SMD, named like the slot. |
| SMD | the text file of one animation (or mesh), written from a slot by the export and read by the compile. |
| Source Tools | Blender Source Tools (BST in script comments), the Blender add-on that writes SMD files (Setup, steps 2-4). |
| terminal | the window you start Blender or `PYTHON` from. Blender prints the lines of the scripts there. |
| rig | the bones of a project, one armature `jinrai_GUN_rig`. `Dummy01` is the root bone of both arms. |
| action | the one Blender action of a project (`jinrai_GUN_animations`). Its slots are the animations (see slot). |
| baked | a slot with a key on every frame, as the shipped slots are (see Working in Blender). |
| `bpy` | Blender as a Python module. With it, `PYTHON` exports without starting Blender. |
| export, compile | the export writes SMDs from the `.blend`; the compile turns SMDs into the game's `.mdl` model files. |
| `.qc`, `.qci` | the compile script of a model (one per team), and a file of lines that scripts include. |
| shipped | a slot or clip that came from the original game. The export keeps its SMD unchanged (see Exporting animations). |
| authored | a slot made here, such as `idletolowempty`. Edit it freely. |
| marker | a named flag on the Blender timeline. Markers are notes on the scene timeline: the scene holds one list for all slots (for example `Slide release starts`). A marker named `SLOT:step` belongs to SLOT, and **Frame range to slot** lists those only. The export ignores markers. |
| `PACE WARN` | an export line that says a new slot moves a bone faster than the shipped clips do (see Exporting animations). |
| ROM | range of motion: the limits on each bone (see Range-of-motion limits). `rom_widen.json` lists the widened limits. |
| Viewmodel panel | the sidebar tab that `viewmodel_tools.py` adds to Blender (see Change an animation). |

## Setup

1. Install Blender 5.2.3 or newer. The files are tested with Blender 5.2.3 and Blender Source Tools 3.4.3.
2. Download Blender Source Tools (a `.zip` file) from steamreview.org/BlenderSourceTools.
3. In Blender, open Edit > Preferences > Add-ons. Open the menu with the arrow at the top right of the add-on list
   and pick **Install from Disk...**. Pick the `.zip` file.
4. Make sure **Blender Source Tools** has a check mark in the add-on list. The export enables the add-on but cannot
   install it: without it the export stops with `Add-on not loaded: "io_scene_valvesource"`.
5. Pick `PYTHON`, the Python every command in this file starts with. Either:
   - a Python 3.13 that has `bpy`: `python -m pip install bpy==5.2.3` (no `bpy` wheel exists for other Python versions).
     In a virtual environment `PYTHON` is that environment's python, for example `~/.local/venvs/bpy/bin/python`. No
     `blender` is needed on PATH then. If `bpy` cannot find the add-on, set `BLENDER_USER_SCRIPTS` to Blender's
     `5.2/scripts` folder that contains `addons/io_scene_valvesource`; or
   - any Python 3.8 or newer with the folder of `blender` (`blender.exe`) on PATH: the build then runs the export in Blender.

   Check it with `PYTHON build_all_viewmodels.py --dry-run`: the first line reads `Python: PATH, bpy 5.2.3`, or
   `Python: PATH, no bpy (blender found on PATH)` for the second choice.
6. Install the Steam tool **Source SDK Base 2013 Multiplayer**. Set `NEO_VIEWMODEL_GAME` to the `game/neo` folder
   of your neo checkout (the folder containing `gameinfo.txt`) if that checkout is not next to neoAssets. Set
   `NEO_VIEWMODEL_COMPILER` to the full path of `studiomdl.exe` (on Linux, a Wine wrapper: see Compiling models) if it
   is outside the default Windows Steam library and off PATH.

On Windows, the commands in this file work in PowerShell and in Command Prompt as written:

- Go to this folder first: `cd neo\modelsrc\weapons` in the neoAssets clone. A path can use `/` or `\`. Put a path
  that has spaces in double quotes.
- If the shell does not find `blender`, add the Blender folder to the path of that shell window. Use the folder
  that holds `blender.exe` on your machine, for example:
  - PowerShell: `$env:Path += ";C:\Program Files\Blender Foundation\Blender 5.2"`
  - Command Prompt: `set "PATH=%PATH%;C:\Program Files\Blender Foundation\Blender 5.2"`
- Keep the `--` in a command. The words after it go to the script, not to Blender.
- `PYTHON` can be `py -3.13` or `python3` where a plain `python` is not found.
- The Viewmodel panel needs no command line. Start Blender, open `viewmodels.blend`, open a Text Editor (the
  Scripting tab has one), pick Text > Open and `viewmodel_tools.py`, then Text > Run Script. **Export gun** then
  runs the export with the same Blender.
- "The terminal" is the window Blender was started from. If Blender was not started from a shell, pick Window >
  Toggle System Console to see the lines the scripts print.

## Change an animation (quick recipe)

After Setup, save `viewmodels.blend` and run `PYTHON build_all_viewmodels.py` from this folder to export and compile every
gun. Add `--export-only` to skip the compile, or a gun name (`tachi`) to build one gun; `--export-only tachi` takes
about 4 s.

For example, to pose a slot of the Tachi:

1. Open the file with the Viewmodel panel: `blender viewmodels.blend --python viewmodel_tools.py`. In the 3D
   Viewport, press N and pick the **Viewmodel** tab.
2. Pick the scene `jinrai_tachi` (top right) and the slot in Dope Sheet > Action Editor > Slot. The panel shows the
   slot's kind: **authored** (a new slot: edit freely) or **shipped** (an original slot: keep it; see Exporting animations).
   Click **Frame range to slot**. **Team** shows the other team's arms; the same keys move both.
3. Pose and key the bones. Click **Check slot**: it selects any bone a range-of-motion limit stops.
4. If such a pose is meant: click **Free selected bones**, key the pose, then click **Widen to this slot** and type
   the reason. This adds a line to `rom_widen.json` and refreshes the limits of every rig (about 8 s).
5. Save and run `PYTHON build_all_viewmodels.py`. Read any `PACE WARN` (Exporting animations). For a single-gun
   export in Blender, **Export gun** saves and exports the gun's project (see What the Viewmodel
   panel prints).
6. Commit the files under `Files to commit:` at the end of the export. It lists every changed file under `neo/modelsrc/weapons`,
   new ones too:
   - `viewmodels.blend` and the changed SMDs.
   - `rom_widen.json` and `rom_spec.json`, if you widened a limit.
   - If you compiled, the `neo/models/weapons/v_*` files of the guns whose compile line says `CHANGED` or `new`, not those
     that say `same animations as repo` (see Compiling models). The repo tracks the compiled models with the sources.
   - Do not commit `*.blend1`: Blender writes it as a backup on every save, and git ignores it.

The export prints the undo commands after `Files to commit:`: `git checkout` for the tracked files it changed and
`git clean` for the untracked files it wrote, each by name. To undo a whole trial instead, run `git checkout -- .` in
the repo root: it reverts every uncommitted edit, `viewmodels.blend` included, and leaves new files (`git status`
lists them as untracked): delete those by name.

### Retime a step

To make a step of a clip start earlier or later, or last longer. Shipped slots (`reload`, `draw`, ...) need the
`--edit-shipped` export in step 7; the steps are the same for an authored slot.

1. Pick the scene and the slot (Change an animation, step 2). Click **Frame range to slot**: the terminal lists the
   slot's frames and the markers named `SLOT:...`. The timeline shows every marker of the scene, also the ones of
   other slots; look at their frames to find the step.
2. In the Dope Sheet, set the current frame to where the step starts. Choose **Select > After Current Frame** to select every key from
   there on, or box-select only the keys of the step.
3. Move the selected keys: press `G`, type the number of frames (`2` is two frames later, `-2` two earlier) and press
   Enter. To make the step slower or faster instead, press `S`, type a factor (`1.25` makes it 25 % longer) and press
   Enter: the range scales around the current frame.
4. Snap the keys to whole frames: **Key > Snap > Selection to Nearest Frame**. Keys on half frames change the
   slot's length.
5. Look at the gap. Moving keys later leaves empty frames: Blender fills them by blending the key before and the key
   after, so the pose eases across the gap. Key a pose in the gap if it should hold or move differently. Moving keys
   earlier must not land on keys that are still there: delete those keys first.
6. Move the markers of the step with the same `G` in the timeline, so each label stays on its step. The export
   ignores markers, so a late marker changes nothing in the SMD.
7. Save and run `PYTHON build_all_viewmodels.py --export-only --edit-shipped GUN` (for example `tachi`; leave out
   `--edit-shipped` for an authored slot). The length of the clip is from its first key to its last key; the `.qc`
   plays the whole SMD, so it needs no edit when the clip gets longer or shorter. A reload time that the game keeps
   in a weapon script or in code is not changed by the export.
8. Read `SHIPPED CHANGED` (the length, the frames and the biggest move) and the `PACE` line (Exporting animations). The old
   and new clips are compared on the same frame numbers, so after a retime every later frame differs and the move and
   turn are large. Judge a retime by `length N -> M frames` and the frames.

## Never edit

The export or a tool writes these files. A hand edit is lost at the next export, or the export refuses it:

- `anims/*.smd` of a project. Edit the slot in Blender and export again.
- The shipped slots (`reload`, `draw`, ...): the export refuses a change unless you run it with `--edit-shipped` (Retime a step).
- `rom_spec.json`: widen a limit through `rom_widen.json`.
- `*.blend1`: Blender's backup. Do not commit it.

## Layout

- `viewmodels.blend`: the Blender file for every viewmodel. It holds one **scene** per gun, called a project:
  `jinrai_tachi` and `jinrai_milso`. Each scene has one rig and one action, and both teams' arms (see One scene per
  gun).
- `PROJECT/` (such as `jinrai_tachi/`): the project's `.qc`, `reference.smd` and `anims/*.smd` (written by the
  export). The scripts take project names.
- `nsf_GUN/` (such as `nsf_tachi/`): the NSF model's `.qc`, `reference.smd` and its shipped clips in `anims/`. It has
  no scene and is never exported: it compiles from these SMDs.
- `GUN/viewmodel.qci` (such as `tachi/viewmodel.qci`): the QC lines both team models of a gun share. Each team's `.qc`
  sets only `$modelname` and includes this file. The MilSO keeps a whole `.qc` per team, as its team models differ
  in more than their bones.
- `arms/textures/` (Jinrai and NSF arms, shared by every weapon) and `GUN/textures/`: preview images the `.blend` loads.
- `rom_limits.py`, `rom_spec.json` and `rom_widen.json`: the range-of-motion limits on the rigs (see
  Range-of-motion limits).
- `merge_teams.py` (developers only; an animator never runs it): the one-time merge of the two team scenes of each gun into one (already applied; kept for the
  record and for a gun added later with two scenes).
- `viewmodel_tools.py`: the Viewmodel sidebar panel (see Change an animation). It is not installed: load it with
  `blender viewmodels.blend --python viewmodel_tools.py`, or, with the file open, Text Editor > Open >
  `viewmodel_tools.py` > Run Script. It always uses the scripts beside the open `.blend`.

Run the command examples from this folder (`neo/modelsrc/weapons`).

### One scene per gun

Each gun has one scene, `jinrai_GUN`: one rig (`jinrai_GUN_rig`) and one action (`jinrai_GUN_animations`). Both
teams' arm meshes are skinned to that rig, so a key moves both. Each team's mesh is in its own collection,
`jinrai_GUN_preview` and `nsf_GUN_preview`; one is visible at a time.

- **Team toggle:** click **Team** in the Viewmodel panel, or click the eye of the two collections in the Outliner.
  It changes only what the viewport shows; the export does not depend on it.
- **Author every slot and marker once**, in that scene.
- **The NSF model has no scene.** It compiles from its shipped SMDs in `nsf_GUN/anims/` (the original NSF clips,
  never rewritten).
- The shipped slots (`reload`, `draw`, ...) stay the original clips. The export fails when a shipped slot's SMD would
  change, unless it runs with `--edit-shipped`; then the changed clip goes to both teams (see Exporting animations).
- `reference.smd` was not changed by the merge: each team's compiled model keeps its own rest pose.
- The MilSO team rigs differ by 0.006 units in the arms. The NSF mesh keeps this only in its compiled model; in the
  scene, `merge_teams.py` re-bound the NSF arm vertices for the preview only, so the NSF arms show as the NSF model
  plays them.

## Working in Blender

1. Open `viewmodels.blend` and pick the project in the **Scene** selector at the top right (for example
   `jinrai_tachi`).
2. All animations of a project live in **one action** (`PROJECT_animations`, such as `jinrai_tachi_animations`), one
   slot per sequence. To work on a slot: select the project's armature (`PROJECT_rig`), open an Action Editor
   (Dope Sheet > Action Editor), and pick the slot in the **Slot** dropdown beside the action name. To add a slot, use
   the new-slot button next to that dropdown and give it the sequence name. Do not rename existing slots: the `.qc`
   and the weapon script use the names. The action browser lists every project's action; keep each rig on its own.
3. Pose the bones of the two arms: `bone forearm01` / `bone hand01` (and the finger bones under `bone hand01`)
   for one arm, `bone forearm` / `bone hand` for the other, both under the root `Dummy01`.
   Key them at the frames you edit. The slots are baked: they have a key on every frame. After you scale or move keys,
   snap them to whole frames (Dope Sheet > Key > Snap > Selection to Nearest Frame). Keys on half frames change the
   slot's length.
   A new slot starts empty: key every bone on every frame of it (select all bones and press I on each frame, or
   copy a shipped slot's keys and edit them). An empty slot fails the export with `EXPORT FAILED: ... Slot NAME ...
   has no keys`.
4. Click **Team** to check the pose on the other team's arms. Save, then export (next section).

### Preview camera

Each scene's camera (`PROJECT_camera`) shows the viewmodel as a player sees it in game on a 16:9 screen
(1920x1080), with default settings and the player standing still. To look through it:

1. Move the mouse over the 3D Viewport.
2. Press Numpad 0, or pick View > Cameras > Active Camera.
3. To leave the camera view, rotate the view with the middle mouse button.

The player's field of view setting (75 to 90) does not change the picture: the game draws the viewmodel with its own
field of view. The camera matches the game this way:

- The game puts the model at the player's eye, then moves it by `ViewModelOffset` (`forward`, `right`, `up`) in
  `game/neo/scripts/weapon_GUN.txt`. The camera moves by the opposite amount instead, so the export is unchanged.
  Forward in Blender is -Y, right is -X, up is +Z, so the camera sits at (right, forward, -up): Tachi (5, 5, 0).
  It looks along -Y with +Z up.
- The lens has a vertical field of view of 46.83 degrees (Sensor Fit: Vertical). That is the game's `VMFov` of 60,
  which Source measures horizontally on a 4:3 screen. The game reads `VMFov` at the top level of the weapon script
  (60 if absent); the `fov` key inside `ViewModelOffset` is not used.
- If a gun's `ViewModelOffset` or `VMFov` changes, move the camera or change its lens to match.

Units: one Blender unit is one Hammer unit. Blender Source Tools writes Blender coordinates to the SMD unchanged;
the "m" that Blender shows is only its label for the metric system at unit scale 1. So the offsets from the weapon
script can be typed into Blender as they are.



### Range-of-motion limits

Each rig's bones carry limits that stop a pose outside the range the bone moves through in the shipped clips. They
prevent a finger that bends backwards or a charging handle that leaves its rail.

- A limited bone has two constraints, `ROM:loc` (Limit Location) and `ROM:rot` (Limit Rotation), in Local Space with
  *Affect Transform* on: a drag, a rotation or a typed value stops at the limit. The bone's Transform panel also
  locks the axes the bone never moves on (for example, a charging handle moves on one axis only).
- The limit is the bone's range in the shipped slots of its gun, plus 0.05 units and 0.5 degrees. Bones
  that move freely (`Dummy01`, the forearms, magazines) have no limit.
- The melee slot (`melee01`, or `melee` on the M41 family) swings the gun parts freely. Their `ROM:*` influence is
  keyed to 0 in that slot and to 1 in the others, so the Influence field shows as keyed.
- Bone collection `ROM limited` (Armature > Bone Collections) holds the limited bones: show or select them there.
- To mute one constraint, click its eye icon in the Bone Constraints tab. To mute or unmute all of them, use
  **Mute limits** / **Unmute** in the Viewmodel panel, or, with Blender closed (it saves the file):
  `blender -b viewmodels.blend --python rom_limits.py -- mute-on` (or `mute-off`). Muted or not, the export is the same.
  Muting leaves the transform locks on; **Free selected bones** clears them too.
- A key that is already outside a limit (pasted, or moved in the Graph Editor) shows clamped in the viewport only.
  The Graph Editor shows the key as it is, and the export fails on it (next section).

The limits come from `rom_spec.json`; do not edit the constraints by hand. To widen a limit for an authored pose,
use **Widen to this slot** in the Viewmodel panel, or add a line to `rom_widen.json`: the gun (folder name without
the team prefix), the bone, the slots the limit must cover, and the reason. For example:

```json
  {"gun": "tachi", "bone": "bone index 06", "slots": ["SLOT"], "why": "the reason the pose is meant"},
```

The margins are in `rom_limits.py`. After an edit by hand, close Blender and run:

```sh
blender -b viewmodels.blend --python-exit-code 1 --python rom_limits.py -- spec
blender -b viewmodels.blend --python-exit-code 1 --python rom_limits.py -- apply
```

`spec` writes `rom_spec.json` from the keyed poses of the shipped slots (the slots the project's `.qc` compiles from
its own `anims/`); `apply` puts its limits on the rigs and saves `viewmodels.blend`. A new shipped slot or a new gun
needs both. `apply` deletes and re-adds every `ROM:*` constraint, so it can run again at any time. Commit
`rom_spec.json` with `viewmodels.blend`. `rom_spec.json` has one section per gun.

## Exporting animations

Run `PYTHON build_all_viewmodels.py` after saving to export and compile all guns. Add `--export-only` to skip
compiling. To limit the build, give gun names such as `tachi`. Add `--verbose` to
print everything: the lines of the checks that passed, the Blender and Source Tools lines and the studiomdl text.

`--dry-run` lists the work and opens no `.blend`. Its first lines are the setup: `Python: PATH, bpy VERSION`, then
`SETUP: this Python cannot export` when it cannot (use the Python of Setup, step 5), then, when it compiles,
`COMPILER PATH` and `GAME PATH`. A problem line names the variable, says whether it is not set or set to a missing
path, and points to Setup, step 6. Then come one `Would ...` line per gun and the last line, `nothing was run; next: ...`:
the command to run, or what to fix first (set the variables, or add `--export-only`). A gun name that does not exist
stops the run with `Unknown guns: NAME. Valid guns: ...`.

For advanced single-gun export options, run the exporter directly:

```sh
blender --background --python-exit-code 1 --python export_viewmodels.py -- jinrai_tachi
blender --background --python-exit-code 1 --python export_viewmodels.py -- jinrai_tachi --edit-shipped
```

The second line is for a shipped slot you meant to change. The direct export prints no `Python:` line and no `Finished
export` line; everything else is the same.

Name the `jinrai_GUN` project; an `nsf_GUN` project has no scene and the export refuses it.

Before it writes any SMD, the export checks the range-of-motion limits: it plays every frame of every slot of the
listed projects and fails when a limit clamps a key. The message names the project, slot, bone, frames and how far
past the limit the key is. Fix the key, or, if the pose is meant, widen the limit (a line in `rom_widen.json`, then
`spec` and `apply`). `rom_limits.py -- check` runs the same check alone. The export itself runs with `ROM:*` muted:
an active constraint changes the exported numbers slightly even when it clamps nothing, so the SMDs are the keys.

The shipped slots stay the original clips. After Source Tools writes them, the export compares each shipped SMD with
the file it replaced:

- A difference of float round-off only (2e-6 or less): the old file is put back (`KEPT`, shown with `--verbose`).
- A real change: every shipped SMD of the project is put back and the export fails. The line says what differs,
  for example `reloadempty: length 64 -> 66 frames; keys differ on frames 54-63 (compared over the first 64 frames);
  54 bones changed; biggest move: 2.76 units ("Dummy01", frame 59)` (length, frames, bones, and the biggest move and
  turn). The fix is to undo the edit in Blender (Ctrl+Z, or delete the keys) and save, or to export again with
  `--edit-shipped`.
- A change you mean: add `--edit-shipped`: `PYTHON build_all_viewmodels.py --export-only --edit-shipped tachi`. The
  export prints `SHIPPED CHANGED` with the same description for each changed file and copies it into `nsf_GUN/anims/`
  when the NSF `.qc` compiles that slot, so the NSF model plays the edited clip too. It also checks the pace of the
  edited slot, against all shipped clips including the old version of that slot (the `PACE WARN` line says
  `edited shipped slot`). The check runs in the run that changes the file: the next run finds the SMD already
  edited and checks nothing. To see it again, run `git checkout -- jinrai_GUN/anims/SLOT.smd`
  and export again.

After the export, it checks the pace of each authored slot (a slot the project's `.qc` does
not compile from its own `anims/`, such as `idletolowempty`) and of each shipped slot edited in this run, against the shipped clips of the project, leaving out `fire*` and `melee*`.
It prints one `PACE WARN` line for each slot with a bone that moves more than 10 % faster than in any of them: the
frames, the number of bones and the worst bone. `--verbose` lists each bone. A bone is judged by:

- hands, forearms and the gun: world speed in units per frame; the gun also its world turn in degrees per frame;
- fingers: their turn on the hand;
- parts on the gun (slide, magazine): their motion on the gun, since the gun carrying them is judged
  itself.

Bones that move no vertex of `reference.smd` (`Dummy01`, `Muzzle`, `Eject`, ...) are skipped. A warning does not fail
the export. Compare the motion with the shipped clip it imitates; if it reads too fast, spread the move over more
frames. When the warning sits on the last frames, the slot ends on a jump to the next pose: spread that move.

### What a good export prints

A no-op export of all guns prints about 6 lines, in this order:

- `Python: PATH, bpy VERSION`: once, first.
- `ROM CHECK (range of motion) N projects, no clamped pose`: once. The range-of-motion check passed.
- `EXPORTED PROJECT N animation SMD files, UNCHANGED`: one line per gun. After an edit it says
  `M CHANGED (reload.smd, ...)` and names the SMDs that changed. `UNCHANGED` means the SMDs equal the files on disk,
  not the repository: a run after an edit says `UNCHANGED in this run; the files below are uncommitted changes from
  an earlier run`.
- `PACE ok PROJECT slot SLOT` for each slot this run wrote differently, or `PACE WARN` with the fix. A slot this run
  did not change prints only its `PACE WARN`; `--verbose` shows the check ran for it.
- `Files to commit:` lists every file under `neo/modelsrc/weapons` that git shows as changed or new
  (this run's and earlier ones), or `Nothing changed` says there is none.
- `Finished export and compile for N guns` (`1 gun`; `Finished export` with `--export-only`) is the success signal.

`--verbose` also prints what is in order, so you can see that a check ran:

- the Blender and Source Tools lines, and one `ROM CHECK` and `Exporting PROJECT` line per gun;
- `KEPT FILE (round-off only: the old file was put back)`: a shipped SMD that was put back unchanged. That is normal;
- `PACE PROJECT N slots, 0 warnings`.

A failure prints one line that starts with `EXPORT FAILED:` and names the project and the fix (`COMPILE FAILED:` for the
compile step), and the command ends with a non-zero exit code. Before an `EXPORT FAILED:` line, a `CLEANUP not kept`
line lists the new files that the failed export had written and removed, so no half-done SMD stays. A compile failure
keeps the exported files. Files a run rewrote stay: `git status` lists them. A `PACE WARN` does not fail the export.


### What the Viewmodel panel prints

Each button prints its lines in the terminal and reports the same text to Blender's status bar (the bottom edge; a
`WARNING` or `ERROR` report also opens a pop-up, and the Info editor lists them all). The status bar shows the last
report of a click.

| button | lines |
| :-- | :-- |
| Frame range to slot | `RANGE reload f0-63; markers: none`, or `markers: reload:STEP f20, ...` for markers named `reload:STEP` |
| Check slot | `CHECK jinrai_tachi SLOT no clamped pose`, or one `CLAMP ...` line per clamped bone and `N clamped bones selected: ...` |
| Free selected bones | `FREED BONES: key the pose, then Widen to this slot` |
| Widen to this slot | `WIDENED BONES for GUN/SLOT; rom_widen.json and rom_spec.json rewritten; N clamps left. Save the file.` |
| Mute limits, Unmute | `MUTED jinrai_tachi` or `UNMUTED jinrai_tachi` |
| Team | `TEAM nsf shown` (status bar only) |
| Export gun | the export's own lines (`EXPORTED`, `PACE`, `CLEANUP`, `Files to commit:`, `Nothing changed`), then one verdict line. A failed export also prints its other lines in the terminal |

The verdict of **Export gun** is the last line, so it is the status bar text. Success:
`EXPORT jinrai_tachi done (exit code 0)`. Failure: `EXPORT FAILED: ...` in the terminal and a red pop-up, then the
status bar reads `EXPORT jinrai_tachi FAILED (exit code 1)`. Read the `EXPORT FAILED:` line in the terminal for the
reason; it is the same text as in a command-line run. Lines of the checks that passed (`ROM CHECK ... no clamped pose`)
show too.

## Compiling models

Run `PYTHON build_all_viewmodels.py` to export and compile both teams' models. Add `--compile-only` to compile from
the SMDs on disk. Close the game if it uses the destination directory.

`studiomdl.exe` comes with the Steam tool Source SDK Base 2013 Multiplayer. To install it, show **Tools** in the
Steam Library list and install that entry. The compiler is `bin\studiomdl.exe` in the tool's folder, by default
`C:\Program Files (x86)\Steam\steamapps\common\Source SDK Base 2013 Multiplayer`. Use the 32-bit one in `bin`, not
the one in `bin\x64`.

To specify the compiler and destination for an individual gun, export it first and then run the compiler helper
with both team projects:

```sh
PYTHON compile_viewmodels.py jinrai_tachi nsf_tachi --compiler "C:/Program Files (x86)/Steam/steamapps/common/Source SDK Base 2013 Multiplayer/bin/studiomdl.exe" --game "C:/src/neo/game/neo"
```

- `--compiler` is the full path of `studiomdl.exe`.
- `--game` is the game directory the models go to. It must contain `gameinfo.txt`: the `game/neo` folder of a neo
  checkout. neoAssets has no `gameinfo.txt`, so it cannot be used.
- Do not add studiomdl options. The script runs studiomdl with a temporary game configuration of its own and does
  not change `gameinfo.txt`.
- The script copies the compiled files (`.mdl`, `.vvd` and the `.vtx` files) into `models/weapons/` of the `--game`
  directory. It overwrites older models there and writes nothing into the source tree.
- It hides the studiomdl text, which is about 90 lines for each model: `--verbose` shows it, with an `Installed PATH`
  line for each file. A failed compile shows the last lines of the studiomdl text and `studiomdl failed on FILE.qc`.
- It prints one line for each call: `Installed 10 files in GAME/models/weapons: v_jinrai_tachi same animations as repo
  (6 noise bytes only); v_nsf_tachi ...`, and for each model that says `CHANGED` or `new` the command that copies it
  into the repo (`To commit v_jinrai_tachi, copy it into the repo: cp ...`). Each model is compared with its copy in `neo/models/weapons/` (the repo copy) before the new files
  go in. The words mean:

  | words | what to do |
  | :-- | :-- |
  | `identical to repo` | nothing: do not commit |
  | `same animations as repo (N noise bytes only)` | nothing: do not commit |
  | `CHANGED` | commit the model's files |
  | `new (not in repo)` | commit the model's files |

  Both teams compile the Jinrai SMDs of an authored slot and of an edited shipped slot, so a change to one gun's Jinrai
  slot shows `CHANGED` for both `v_jinrai_GUN` and `v_nsf_GUN`.

  The noise bytes are known and harmless: studiomdl leaves some pointer slots of the `.mdl` uninitialized, so even a
  compile of unchanged SMDs differs from the repo copy by up to a dozen bytes (the `.vvd` and `.vtx` files do not
  differ). The script treats a `.mdl` of the same size with at most 24 differing bytes as that. It is a rule of thumb: if
  you edited a clip and the line says `same animations`, check `git status` for the SMDs.

On Linux, run `studiomdl.exe` with Wine. Save the script below as a file of your own (for example `~/bin/studiomdl-wine`,
then `chmod +x` it) with your own path to `studiomdl.exe` in the last line. Set `NEO_VIEWMODEL_COMPILER` to the
file's full path for the build script, or pass it as `--compiler` below. The wrapper turns path arguments into Windows paths:

```bash
#!/bin/bash
args=()
for arg in "$@"; do
    if [ -e "$arg" ]; then args+=("$(winepath -w "$arg")"); else args+=("$arg"); fi
done
exec wine "$HOME/sdk2013mp/bin/studiomdl.exe" "${args[@]}"
```

```sh
PYTHON compile_viewmodels.py jinrai_tachi nsf_tachi --compiler ~/bin/studiomdl-wine --game ~/src/neo/game/neo
```

### See the model in game

1. Start a game that runs from the `--game` directory (a neo build that uses that `game/neo` folder). The compile
   put the models there, so there is nothing to copy. If the game ran during the compile, start it again.
2. Load a map, take the weapon, and play the animation (draw, reload, ...).
3. To keep the result, run the `cp` (Windows: `copy`) commands the compile printed: they copy the models that say
   `CHANGED` or `new` from the game directory's `models/weapons/` to neoAssets `neo/models/weapons/`. Commit them with
   the sources. The repo tracks the compiled models there. Copy only those: a compile of an unchanged gun differs from
   the repo copy by a few noise bytes that mean nothing.

The CMake configure step of neo copies neoAssets files into `game/neo` and can replace models compiled there.
Compile again after a configure, or do step 3 first in the neoAssets checkout that the configure uses.


## Lowered pistols with an empty magazine

The Tachi and the MilSO hold their slide back when empty (`idle01empty`). Their shipped lowered clips (`idletolow`,
`lowidle`, `lowtoidle`) show the slide forward, so each scene has three authored slots for an empty gun:
`idletolowempty`, `lowidleempty` and `lowtoidleempty`. Each is the shipped clip with the slide and its catch held at
their `idle01empty` pose; no other bone differs.

- `lowidleempty` carries the activity `ACT_VM_IDLE_LOWERED_EMPTY`; the game plays it instead of `lowidle` while the
  magazine is empty.
- The two transitions connect node `0` (the idles) with node `3` (`lowidleempty`), so the engine plays them on the
  way into and out of the empty lowered pose, as it plays `idletolow` and `lowtoidle` for a loaded gun.
- Both team models compile the Jinrai SMDs of these slots. The MilSO NSF arms then sit 0.006 units from the NSF rig
  while lowered (see One scene per gun).

## Adding a gun

Files in neoAssets (this repo):

- `neo/modelsrc/weapons/viewmodels.blend`: one scene `jinrai_GUN`. Start from a copy of a similar scene
  (Scene selector > New Scene > Full Copy), name the scene, rig and action after the project (`jinrai_GUN`,
  `jinrai_GUN_rig`, `jinrai_GUN_animations`), and set the scene's Source Engine Export path to `//jinrai_GUN/`. Name
  the camera `jinrai_GUN_camera` and place it from the gun's `ViewModelOffset` (see Preview camera). The export finds
  the rig and the action by these names and fails for a project that does not follow them. Import the NSF preview
  into a second scene `nsf_GUN` with its own rig, then run `merge_teams.py -- GUN` to move it onto the Jinrai rig.
- `neo/modelsrc/weapons/TEAM_GUN/`: the `.qc`, `reference.smd` and `anims/`, for each team (the NSF `anims/` holds
  the shipped clips).
- `neo/modelsrc/weapons/GUN/viewmodel.qci`: the QC lines the two teams share.
- `neo/modelsrc/weapons/rom_spec.json`: once the shipped slots are in, run `rom_limits.py -- spec` and `apply`
  (Range-of-motion limits) so the new rigs get their limits.
- `neo/models/weapons/v_TEAM_GUN.*`: the compiled models.
