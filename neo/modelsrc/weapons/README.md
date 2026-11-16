# Weapon model sources

The Tachi and ZR68C viewmodels are the first weapons maintained under these conventions, followed by the ZR68-S,
ZR68-L, Kyla, MilSO, AA13, SRS, PZ252, the MPN45 family (MPN45, MPN45-S), the SRM family (SRM, SRM-S), the
Jitte family (Jitte, Jitte-S), the M41 family (M41, M41-S, M41-L), the MX family (MX, MX-S) and the Supa-7.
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
| authored | a slot made here, such as `drawunloaded`. Edit it freely. |
| marker | a named flag on the Blender timeline. Its frame sets a time in the phases file. |
| step | one stage of a reload: `1_unload` (old magazine out), `2_load`, `3_cycle` (see Naming). |
| composite | a sequence the export builds by gluing parts of slots together (`composites.txt`). |
| glued clip | a composite that plays when a switch interrupts a reload. Its `$sequence` line is in `glued.qci`. |
| resume clip | a glued clip that continues a reload after the player switched away and back (see Reload resume animations). |
| join | the frame where the glued parts meet: the draw clip ends and the rest of `reload` goes on. |
| seam | the join as the export checks it: the poses on both sides are eased together over 3 frames, and the `SEAM` line gives the gap against a limit (see Exporting animations). |
| marker suffix | the part after the dot in a marker name such as `reload:2_load.sound`: `.join`, `.sound`, `.sound2` (see Naming). A marker without a suffix is the step's ammo time. |
| marker kind | what a marker times, set by its suffix: ammo, sound, sound2 or join (the table under Markers and times). |
| `.exit` | not a marker kind of its own: `composites.txt` can name any suffixed marker as a frame, such as `reload:0-2_load.exit`. No shipped gun uses it. |
| `FAMILY NOTE`, `FAMILY WARN` | export lines about a family variant: a note says a variant's own marker did not follow a base marker you moved; a warn says a variant scene has a new slot that is not exported (see Gun families). |
| phases file | `neo/scripts/weapon_GUN_reload_phases.txt`: per sequence and reload step, when the ammo counter changes and its sounds play. The export writes its times. |
| ammo time | the moment of a reload step when the ammo counter takes the new rounds. A step marker sets it. Without a marker the game counts the rounds a fixed short time before the clip ends. |
| sound piece | a short wav cut from a gun's whole reload sound, for one step (see Sound pieces). |
| family base, family variant | a base gun and the guns that compile its glued clips, such as the ZR68C and the ZR68-S (see Gun families). |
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
about 4 s. All guns take about 30 s to export and about 80 s with the compile.

For example, to pose a slot of the Tachi:

1. Open the file with the Viewmodel panel: `blender viewmodels.blend --python viewmodel_tools.py`. In the 3D
   Viewport, press N and pick the **Viewmodel** tab.
2. Pick the scene `jinrai_tachi` (top right) and the slot in Dope Sheet > Action Editor > Slot. The panel shows the
   slot's kind: **authored** (a new slot: edit freely) or **shipped** (an original slot: keep it; see Exporting animations).
   Click **Frame range to slot**. **Team** shows the other team's arms; the same keys move both.
   In a family base scene (`jinrai_zr68c`), **Variant** shows a variant's gun (silencer, scope) on the same keys.
3. Pose and key the bones. Click **Check slot**: it selects any bone a range-of-motion limit stops.
4. If such a pose is meant: click **Free selected bones**, key the pose, then click **Widen to this slot** and type
   the reason. This adds a line to `rom_widen.json` and refreshes the limits of every rig (about 8 s).
5. Save and run `PYTHON build_all_viewmodels.py`. Read any `PACE WARN` (Exporting animations). For a single-gun
   export in Blender, **Export gun** saves and exports the gun's project and its family variants, if any (see What the
   Viewmodel panel prints).
6. Commit the files under `Files to commit:` at the end of the export. It lists every changed file under
   `neo/modelsrc/weapons` and `neo/scripts`, new ones too:
   - `viewmodels.blend`, the changed SMDs and the changed phases files. A family variant uses its base gun's phases
     file, so a base-gun edit changes that one file. The ZR68-S is the one variant with a file of its own; the export
     fills it from the ZR68-S's own markers, and from the ZR68C's where it has none (see Gun families).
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
6. Move the markers of the step with the same `G` in the timeline, so each label stays on its step. Markers drive
   reload timing: see Retime a reload step, below.
7. Save and run `PYTHON build_all_viewmodels.py --export-only --edit-shipped GUN` (for example `tachi`; leave out
   `--edit-shipped` for an authored slot). The length of the clip is from its first key to its last key; the `.qc`
   plays the whole SMD, so it needs no edit when the clip gets longer or shorter. A reload time that the game keeps
   in a weapon script or in code is not changed by the export.
8. Read `SHIPPED CHANGED` (the length, the frames and the biggest move) and the `PACE` line (Exporting animations). The old
   and new clips are compared on the same frame numbers, so after a retime every later frame differs and the move and
   turn are large. Judge a retime by `length N -> M frames` and the frames.

### Retime a reload step

To retime a reload step (the moment the ammo counter changes, or a sound starts), move its marker:

1. Pick the project scene. All markers of a project are on its one timeline.
2. Click the marker in the timeline, then Marker > Move (G) and type the number of frames.
3. Frames / 30 = seconds: 3 frames move the time by 0.1 s. The marker's name says which time it moves:

   | marker | time it moves |
   | :-- | :-- |
   | `STEP` (such as `2_load`) | `ammo`: the ammo counter takes the step's rounds |
   | `STEP.sound` | `sound`: the step's first sound starts |
   | `STEP.sound2` | `sound2`: the step's second sound starts |

4. Save and export. The export prints `PHASES ... CHANGED` and one `old -> new` line for each time that moved.
   The sound times of the step do not move with its marker (next paragraph).
5. Check: the `old -> new` change is the frames moved / 30 (3 frames: +0.100 s), then play the reload in game with
   `sv_neo_reload_experimental 1`.

Sound markers (`.sound`, `.sound2`) do not move with the step marker: move each one too. A variant with its own
phases file (the ZR68-S) does not move either: after you move a base-gun marker that the variant also has, the export
prints `FAMILY NOTE` and the variant's marker frames that differ from the base's. Move them too if the motion should
match. A base marker the variant lacks, or a marker you did not move, prints no note.

## Never edit

The export or a tool writes these files. A hand edit is lost at the next export, or the export refuses it:

- `anims/*.smd` of a project, composites included (such as `drawunloaded_reload.smd`). Edit the slot in Blender and
  export again.
- The times in `neo/scripts/weapon_GUN_reload_phases.txt`. Move a marker instead. You edit the rows, `resume` and
  `sound_name` by hand.
- The shipped slots (`reload`, `draw`, ...): the export refuses a change unless you run it with `--edit-shipped` (Retime a step).
- `rom_spec.json`: widen a limit through `rom_widen.json`.
- `*.blend1`: Blender's backup. Do not commit it.

## Layout


- `viewmodels.blend`: the Blender file for every viewmodel. It holds one **scene** per gun, called a project:
  `jinrai_tachi`, `jinrai_zr68c`, `jinrai_zr68s`, `jinrai_zr68l`, `jinrai_klya9` (the Kyla), `jinrai_milso`,
  `jinrai_aa13`, `jinrai_srs`, `jinrai_pz` (the PZ252), `jinrai_mpn` (the MPN45, unsilenced) and `jinrai_mpn_s` (the
  MPN45-S, the game's default MPN45), `jinrai_srm`, `jinrai_srm_s`, `jinrai_jitte`, `jinrai_jittes` (the Jitte-S,
  scoped), `jinrai_mosok41` (the M41), `jinrai_mosok41s` (the M41-S), `jinrai_mosok41l` (the M41-L), `jinrai_mx`,
  `jinrai_mxs` (the MX-S, silenced) and `jinrai_shotgun` (the Supa-7). Each scene has one rig and one action, and
  both teams' arms (see One scene per gun).
- `PROJECT/` (such as `jinrai_tachi/`): the project's `.qc`, `reference.smd`, `anims/*.smd` (written by the
  export) and `composites.txt` (if used). The scripts take project names.
- `nsf_GUN/` (such as `nsf_zr68c/`): the NSF model's `.qc`, `reference.smd` and its shipped clips in `anims/`. It has
  no scene and is never exported: it compiles from these SMDs and, for guns with glued clips, from the Jinrai glued clips.
- `jinrai_GUN/glued.qci` (guns with glued clips, now the ZR68C, ZR68-L, Kyla, AA13, SRS, PZ252, MPN45, SRM, Jitte,
  M41 and MX): the `$sequence` lines of the glued clips, read from `jinrai_GUN/anims/`. Both team `.qc` files include
  it, so the NSF model compiles the Jinrai glued clips. The variants of a gun family include their base gun's file
  instead (see Gun families). The Supa-7's file holds an authored slot instead (see Supa-7 pump).
- `GUN/viewmodel.qci` (such as `tachi/viewmodel.qci`): the QC lines both team models of a gun share. Each team's `.qc`
  sets only `$modelname` and includes this file. Some guns also keep `$definebone` per team. The MilSO keeps a whole
  `.qc` per team, as its team models differ in more than their bones.
- `arms/textures/` (Jinrai and NSF arms, shared by every weapon) and `GUN/textures/`: preview images the `.blend` loads.
- `rom_limits.py`, `rom_spec.json` and `rom_widen.json`: the range-of-motion limits on the rigs (see
  Range-of-motion limits).
- `merge_teams.py` (developers only; an animator never runs it): the one-time merge of the two team scenes of each gun into one (already applied; kept for the
  record and for a gun added later with two scenes).
- `variant_preview.py` (developers only): the one-time build of the variant guns in the family base scenes (already applied; see Gun
  families, Variant toggle). It stops at a scene that already has gun collections.
- `glue.py`: the glued clips and the phases file; the export uses it (see Reload resume
  animations).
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
- **Author every slot and marker once**, in that scene: new slots (`drawunloaded`, `drawtocycle`, `skipcycle`, ...) and edits of shipped slots. For
  guns with glued clips, the Jinrai project holds `composites.txt` and `glued.qci`, and the export writes the phases file.
- **The NSF model has no scene.** It compiles from its shipped SMDs in `nsf_GUN/anims/` (the original NSF clips,
  never rewritten) and, when the gun has glued clips, from `jinrai_GUN/anims/` through `../jinrai_GUN/glued.qci`. So both
  teams play one motion for every new clip.
- The shipped slots (`reload`, `draw`, ...) stay the original clips. The export fails when a shipped slot's SMD would
  change, unless it runs with `--edit-shipped`; then the changed clip goes to both teams (see Exporting animations).
- `reference.smd` was not changed by the merge: each team's compiled model keeps its own rest pose.

The Tachi and the MilSO have no glued clips; their phases files only track the chamber (see Chamber tracking for
pistols). The Kyla has one glued clip (see Reload resume for the Kyla).

### Gun families

A variant compiles the glued clips of its base gun, so the base gun authors the new slots for the whole family:

| base gun | variants that compile its glued clips |
| :-- | :-- |
| ZR68C (`jinrai_zr68c`) | ZR68-S |
| MPN45 (`jinrai_mpn`) | MPN45-S |
| SRM (`jinrai_srm`) | SRM-S |
| Jitte (`jinrai_jitte`) | Jitte-S |
| M41 (`jinrai_mosok41`) | M41-S, M41-L |
| MX (`jinrai_mx`) | MX-S |

- Both team `.qc` files of a variant end with `$include "../jinrai_BASE/glued.qci"`. The variant has no
  `composites.txt`, no `glued.qci` and no authored or glued SMDs.
- The variant's scene keeps its shipped slots and the step markers on its `reload`. Its export writes the shipped
  slots. The variant uses the base's phases file; the export fails if the variant's markers, laid over the base's,
  would change a time in it (only the ZR68-S has a phases file of its own; the other variants use the base's). It also fails if a variant marker moves a join (the glued
  clips are built at the base's frames). A new slot left in a variant scene prints `FAMILY WARN` and is not exported:
  author it on the base gun.
- Exporting a base gun also exports its variants (checking their markers). Compile the base and its variants.
- A marker you move on the base gun changes the base's times only. A variant keeps its own markers on its own
  `reload`. If the variant uses the base's phases file, the export fails until the variant's marker is at the same
  frame: move it too. The ZR68-S has its own phases file, so nothing forces it; move its marker when the motion
  should match.
- A bone the base's SMDs lack (a silencer, a scope) stays at the variant's own rest pose in the glued clips; the
  shared bones, the `Muzzle` and `Eject` points included, follow the base. The M41-S and M41-L glued clips put the
  base's `Muzzle` on variant-only parts. Those clips do not fire.
- Not in a family: the ZR68-L (its own `reload` motion, markers and sounds). It authors its own slots.
- **Variant toggle:** the base scene shows each variant's gun on the base rig and action, to check a new slot on
  every gun that plays it. The team collections hold the arms only; the guns are in collections `BASE_gun` and
  `VARIANT_gun` (such as `mpn_gun`, `mpn_s_gun`), one visible at a time. Pick the gun in the **Variant** dropdown of
  the Viewmodel panel, or click the eye of its collection in the Outliner. The MPN45 scene lists `mpn_s` as the game
  default: `weapon_mpn.txt` uses the suppressed model.
- The variant gun has no bones of its own in that scene.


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
   slot's length and the glued clips follow.
   A new slot starts empty: key every bone on every frame of it (select all bones and press I on each frame, or
   copy a shipped slot's keys and edit them). An empty slot fails the export with `EXPORT FAILED: ... Slot NAME ...
   has no keys`.
4. Place markers on the timeline (Marker menu > Add Marker, then rename). Marker names are listed in Reload resume
   animations. All markers of a project are on one timeline, whichever slot is open: name each marker after the slot
   it belongs to, such as `reload:2_load`, not after the slot you are viewing.
5. Click **Team** to check the pose on the other team's arms. Save, then export (next section).

`drawunloaded` (frames 0-32) is a one-handed draw with the magazine or cylinder out: the draw brings the gun up, then the hands
tilt to the pose of `reload` at its join marker. The last frame must match that pose; a small difference is eased at
export.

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
  Forward in Blender is -Y, right is -X, up is +Z, so the camera sits at (right, forward, -up): ZR68C (8, 10, 0),
  Tachi (5, 5, 0). It looks along -Y with +Z up.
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
compiling. To limit the build, give gun names such as `tachi`; a base gun brings its family variants. Add `--verbose` to
print everything: the lines of the checks that passed, the Blender and Source Tools lines, the studiomdl text and the
whole phases text.

`--dry-run` lists the work and opens no `.blend`. Its first lines are the setup: `Python: PATH, bpy VERSION`, then
`SETUP: this Python cannot export` when it cannot (use the Python of Setup, step 5), then, when it compiles,
`COMPILER PATH` and `GAME PATH`. A problem line names the variable, says whether it is not set or set to a missing
path, and points to Setup, step 6. Then come one `Would ...` line per gun and the last line, `nothing was run; next: ...`:
the command to run, or what to fix first (set the variables, or add `--export-only`). A gun name that does not exist
stops the run with `Unknown guns: NAME. Valid guns: ...` (a sound folder name such as `zr68` is not a gun: use
`zr68c`, `zr68l` or `zr68s`).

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

After it writes the glued clips, the export checks the pace of each authored slot (a slot the project's `.qc` does
not compile from its own `anims/`, such as `drawunloaded`) and of each shipped slot edited in this run, against the shipped clips of the project, leaving out `fire*` and `melee*`.
It prints one `PACE WARN` line for each slot with a bone that moves more than 10 % faster than in any of them: the
frames, the number of bones and the worst bone. `--verbose` lists each bone. A bone is judged by:

- hands, forearms and the gun: world speed in units per frame; the gun also its world turn in degrees per frame;
- fingers: their turn on the hand;
- parts on the gun (slide, bolt handle, magazine, clasp): their motion on the gun, since the gun carrying them is judged
  itself.

Bones that move no vertex of `reference.smd` (`Dummy01`, `Muzzle`, `Eject`, ...) are skipped. A warning does not fail
the export. Compare the motion with the shipped clip it imitates; if it reads too fast, spread the move over more
frames. When the warning sits on the last frames, the slot ends on a jump to the next pose: spread that move.

A sequence made of parts of other animations is written after the export, when the project folder has a `composites.txt`.
Each line names the output animation and its parts in order; a part is a slot, `slot:first-last` for a frame range
(inclusive, an empty `last` runs to the end), or `slot@step-last` to start after the step's join marker (see below).
For example, `drawunloaded_reload drawunloaded reload@1_unload-` writes
`anims/drawunloaded_reload.smd`: all of the `drawunloaded` slot, then `reload` from the frame after
the marker `reload:1_unload.join` to its end. Across each join, the last 3 frames of the previous part are eased onto the pose the
next part continues from (`blend=N` at the end of the line sets the count). The export fails if the gap
exceeds 0.5 units or 2 degrees; its `SEAM` line gives the gap and the limit. A failed seam prints `SEAM TOO FAR`
with the slot, the marker and the frame to pose (see Add a resume clip).

A composite has no slot or action in Blender, so it is not in the action browser: it is an export output, like the
compiled model. Do not edit its SMD; edit the slots it is made of and export again.

### What a good export prints

A no-op export of all guns prints about 25 lines, in this order:

- `Python: PATH, bpy VERSION`: once, first.
- `ROM CHECK (range of motion) N projects, no clamped pose`: once. The range-of-motion check passed.
- `EXPORTED PROJECT N animation SMD files, UNCHANGED`: one line per gun. After an edit it says
  `M CHANGED (reload.smd, ...)` and names the SMDs that changed. `UNCHANGED` means the SMDs equal the files on disk,
  not the repository: a run after an edit says `UNCHANGED in this run; the files below are uncommitted changes from
  an earlier run`.
- After an edit that moves a glued clip: `SEAM NAME seam gap ...: ok, limit 0.5 u / 2 deg`, `COMPOSED NAME N frames
  CHANGED (84 -> 90 frames, or poses changed)`, then `PHASES FILE CHANGED (times in seconds)` and one line per time
  that moved, such as `drawunloaded_reload 2_load ammo: 1.400 -> 1.500`.
- `PACE ok PROJECT slot SLOT` for each slot this run wrote differently, or `PACE WARN` with the fix. A slot this run
  did not change prints only its `PACE WARN`; `--verbose` shows the check ran for it.
- Warnings, each with the fix: `GLUED WARN FILE does not include glued.qci ...` (add the `$include` line it names),
  `PHASES WARN marker SLOT:STEP has no row in FILE ...` (add the row or delete the marker), `RESUME WARN FILE: the
  resume clip NAME has no sound rows ...` (the clip plays silent: add the sound rows), `RESUME WARN ... row STEP
  sound_name NAME has no wav at PATH` (add the wav, see Sound pieces) and `FAMILY WARN`.
- `FAMILY NOTE VARIANT has its own phases file and markers ...`: a base-gun change did not move the variant (see
  Change an animation).
- `Files to commit:` lists every file under `neo/modelsrc/weapons` and `neo/scripts` that git shows as changed or new
  (this run's and earlier ones), or `Nothing changed` says there is none.
- `Finished export and compile for N guns` (`1 gun`; `Finished export` with `--export-only`) is the success signal.

`--verbose` also prints what is in order, so you can see that a check ran:

- the Blender and Source Tools lines, and one `ROM CHECK` and `Exporting PROJECT` line per gun;
- `KEPT FILE (round-off only: the old file was put back)`: a shipped SMD that was put back unchanged. That is normal;
- `SEAM`, `COMPOSED NAME N frames UNCHANGED` and `READY CLIP ok (N sounds)` for each glued clip;
- `PHASES FILE UNCHANGED` with the whole text of the file, and `PACE PROJECT N slots, 0 warnings`;
- `FAMILY VARIANT compiles the glued clips of BASE: no action needed`.

A failure prints one line that starts with `EXPORT FAILED:` and names the project and the fix (`COMPILE FAILED:` for the
compile step), and the command ends with a non-zero exit code. Before an `EXPORT FAILED:` line, a `CLEANUP not kept`
line lists the new files that the failed export had written and removed, so no half-done SMD stays. A compile failure
keeps the exported files. Files a run rewrote stay: `git status` lists them. A `PACE WARN` does not fail the export.
A `READY` problem fails it: a sound of the clip plays past the clip's last frame, so lengthen the slot or move the
sound marker earlier.


## Chamber tracking for pistols (MilSO, Tachi)

The MilSO and the Tachi keep their shipped `reload` and `reloadempty` and get no glued clips. Each scene carries two
markers, `reloadempty:3_cycle` and `reload:3_cycle`, at the ammo time (see Terms; today the game counts the round
a short fixed time before the clip ends: MilSO f50, Tachi f52), and the export writes `weapon_milso_reload_phases.txt` and
`weapon_tachi_reload_phases.txt` from them: the time the chamber holds a round. They have no resume clip (see Reload resume animations). A switch after the ammo time then keeps the chambered round instead of replaying `reloadempty`.

## Reload resume for the Kyla

The Kyla is a double-action revolver: its reload throws the cylinder out and puts a new one in. It has no chamber and
no cycle step, so the gun is ready as soon as the new cylinder is in. Its scene `jinrai_klya9` carries these markers on
`reload`:

| marker | frame | meaning |
| :-- | :-- | :-- |
| `reload:1_unload` | f17 | the old cylinder leaves the gun; its rounds are gone |
| `reload:1_unload.join` | f28 | the last frame before the new cylinder shows in the support hand |
| `reload:2_load.sound` | f36 | the first sound of the load (`weapon_kyla.reload_load`) |
| `reload:2_load` | f53 | the new cylinder is in, after the last click; the ammo counter takes the rounds here |

When the player switches weapons after `1_unload` and before the reload ends, the draw plays `drawunloaded_reload`:
the authored `drawunloaded` slot (the shipped `draw` with the cylinder off screen, then a 6-frame tilt to the `reload`
pose at f28), then `reload` from f29. The support hand stays off screen until the new cylinder comes in, as in `reload`.
A switch after `2_load` keeps the six rounds and plays the plain draw; a switch before `1_unload` cancels the reload.

## Reload resume animations

When the player switches weapons after the old magazine or cylinder is out (`1_unload`) or the fresh one is in (`2_load`),
and before the reload ends, the reload continues when the gun is drawn again (neo, while `sv_neo_reload_experimental` is 1).
A reload with a round chambered keeps that round and leaves out the bolt pull. Each gun with glued clips has resume
animations for its reload steps. The ZR68C is one example; it has four glued clips besides `reload`:

| sequence | plays when | made of |
| :-- | :-- | :-- |
| `drawunloaded_reload` | drawn after `1_unload`, chamber empty | `drawunloaded`, then `reload` from f31 |
| `drawtocycle_reload` | drawn after `2_load`, chamber empty | `drawtocycle`, then `reload` from f61 (the bolt pull) |
| `reload_skipcycle` | a reload with a round chambered | `reload` f0-56, then `skipcycle` (no bolt pull) |
| `drawunloaded_reload_skipcycle` | drawn after `1_unload` of `reload_skipcycle` | `drawunloaded`, `reload` f31-56, `skipcycle` |

The `"resume"` key on a row of the phases file names the clip to draw after that step.

Each family variant compiles its base gun's glued clips (Gun families). The ZR68-S compiles the ZR68C's clips; the
ZR68-L has its own clips, made with the ZR68C's transitions moved onto its own poses at each end, with the same
frame counts. Their step markers sit at `1_unload` f20 and `2_load` f42. The ZR68-S uses the ZR68C sound pieces
(`weapon_zr68.reload_*`); the ZR68-L has its own (`weapon_zr68l.reload_*`). Other families use their own sounds.

The AA13 has the same four clips. It joins `reload` after f58 (the drum fully out) and f112, and leaves it at f104,
the drum seat. Slots: `drawunloaded` f0-44, `drawtocycle` f0-37, `skipcycle` f0-18. Its unload step has two sound
pieces (`reload_unload`, `reload_unload_part2`: the release tick and the drum pull).

The SRS (bolt action) has the same four clips. It joins `reload` after f30 (its magazine moves into the hand there)
and f79, and leaves it at f56, the magazine seat. Slots: `drawunloaded` f0-38, `drawtocycle` f0-31, `skipcycle`
f0-16 (ends on `idle` f0: the SRS idle sequence has no `01`). Its `charge` sequence (the bolt after each shot) is
unchanged; the marker `charge:3_cycle` (f25, the bolt home) gives the `charge` row of the phases file, the time
the next round counts as chambered after a shot.

The PZ252 (drum-fed) has the same four clips. It joins `reload` after f70 and f143, and leaves it at f143, after
the drum latch and its jerk (the load step is credited at f121, the drum seat; its third sound, the latch, plays in
the full and after-unload clips only). Slots: `drawunloaded` f0-40, `drawtocycle` f0-30, `skipcycle` f0-11. Its
unload step has two sound pieces and its load step three.

The MPN45 has the same four clips, and the MPN45-S compiles them (Gun families). It joins `reload` after f27 and
f72, and leaves it at f51 (the magazine seat; it has no tap). Slots: `drawunloaded` f0-51, `drawtocycle` f0-45,
`skipcycle` f0-13. Its `3_cycle.sound` marker sits on the f72 join, which `drawtocycle_reload` replaces with the last
frame of `drawtocycle`, so that slot carries its own `drawtocycle:3_cycle.sound` marker at f45.

The SRM has the same four clips, and the SRM-S compiles them (Gun families). It joins `reload` after f33 and f75,
and leaves it at f58, the magazine seat (no tap). Slots: `drawunloaded` f0-34, `drawtocycle` f0-32, `skipcycle`
f0-11.

The Jitte has the same four clips, and the Jitte-S compiles them (Gun families). It joins `reload` after f40 (its
magazine moves into the hand there, off screen) and f72, and leaves it at f66, the magazine seat (no tap). Slots:
`drawunloaded` f0-50, `drawtocycle` f0-41, `skipcycle` f0-19. As on the MPN45, `drawtocycle` carries its own
`drawtocycle:3_cycle.sound` marker (f41) for the cycle sound on the join.

The M41 has the same four clips, and the M41-S and M41-L compile them (Gun families). It joins `reload` after f31
and f93 (the handle pull starts at f94), and the `skipcycle` clips leave `reload` at f77, after the magazine tap.
Slots: `drawunloaded` f0-33 (draw, then a 9-frame tilt), `drawtocycle` f0-39 (draw, then a 15-frame reach),
`skipcycle` f0-20 (support hand back through the start of `reload`).

The MX has the same four clips, and the MX-S compiles them (Gun families). It joins `reload` after f30 and f61, and
leaves it at f56, after the magazine tap. Slots: `drawunloaded` f0-37, `drawtocycle` f0-32, `skipcycle` f0-14. Its
load step has one sound piece, the tap.

The animator makes the motion look right and places markers; the export does the frame and time arithmetic.

### Naming

| name | meaning |
| :-- | :-- |
| `1_unload`, `2_load`, `3_cycle` | reload steps: old magazine out, new magazine in, round chambered. The number belongs to the step type; a gun without a step skips its number. |
| `reload:1_unload` | step marker on `reload`: the frame the step is done and its ammo counts, and the default join of a resume composite (`reload@1_unload`) |
| `reload:1_unload.join` | optional: moves that join (the ZR68C joins at f30, after the ammo point at f21) |
| `reload:2_load.join` | the join after `2_load` (f60): the bolt reach is done, the handle has not moved |
| `reload:2_load.exit` | where a reload with a round chambered leaves `reload` (f56, after the tap) |
| `slot:step.sound`, `.sound2` | sound markers: when each of the step's sounds first hits |
| `drawunloaded` | authored slot: a one-handed draw with the magazine or cylinder out, up to the join pose (Source style, as `drawempty`) |
| `drawtocycle` | authored slot: the shipped `draw` (f0-24), then a reach to the `reload` pose at f60 (f31) |
| `skipcycle` | authored slot: from the `reload` pose at f56 back to `idle01` f0 (f9), magazine seated |
| `drawunloaded_reload` | generated example: `drawunloaded` glued to the rest of `reload`. Pattern: the parts in play order, joined by `_`. |
| ZR68C `weapon_zr68.reload_unload`, `reload_load`, `reload_load_tap`, `reload_cycle` | sound entries of a step, named `reload_<step>`; a step's extra sound adds the action it plays (`_tap`: the tap after loading), wav files named the same. A glued clip plays these pieces; `reload` plays its whole original sound. |

A marker whose name does not match `SLOT:STEP[.kind]` is a note for people. The export ignores it.

A resume after step N plays only the sounds of the steps after N: a resume after `2_load` would never play the tap.
The export fails when a resume's table lists step N or earlier.

### Markers and times

- The `drawunloaded` and `drawtocycle` slots hold only the new motion. Each ends on the `reload` pose at its join
  marker; `skipcycle` starts on the `reload` pose at `2_load.exit`. A small difference is eased out at export.
- A `composites.txt` range may end at a marker: `reload:0-2_load.exit` is `reload` f0-56.
- The export shifts the timing markers into every composite and rewrites every time in
  `neo/scripts/weapon_<gun>_reload_phases.txt`, the `ReloadPhases` block that neo's weapon script includes with `#base`.
  A row without a marker fails the export, and so does an ammo time at or after the sequence's last frame.
- A marker sits on a frame of the slot it is named after, and is copied to every composite that uses that frame.
  Worked example: `reload:2_load.sound` is at frame 39 of `reload`. `drawunloaded_reload` is the `drawunloaded`
  slot (33 frames, composite frames 0-32) followed by `reload` from frame 31 (join 30, plus 1). Frame 39 of `reload`
  becomes composite frame 33 + (39 - 31) = 41, so the phases file gets `"sound" "1.367"` (41 / 30 fps) on the
  `2_load` row of `drawunloaded_reload`. `reload` itself lists no `2_load` sound: it plays whole, as the original game does.
  The marker still goes on `reload`, because that is where the frame is.
- Marker kinds (the sound's own length comes from its wav, see Sound pieces):

  | marker | phases field | what it times |
  | :-- | :-- | :-- |
  | `SLOT:STEP` | `ammo` | the ammo counter takes the step's rounds |
  | `SLOT:STEP.sound` | `sound` | the step's first sound starts |
  | `SLOT:STEP.sound2` | `sound2` | the step's second sound starts |
  | `SLOT:STEP.join` | none | the join of a glued clip moves (the step marker is the default join) |

  Moving a marker changes only its own field: the sound markers stay where they are.
- A row's `"resume"` key names the sequence the draw plays when a switch interrupts that sequence after the step.
  The export keeps the key and fails unless it names a composite that joins that sequence after the row's step
  (a part such as `reload@1_unload` in `composites.txt`). In a glued clip, the composite may instead join the
  part the step came from: `reload_skipcycle`'s `1_unload` comes from `reload`, so its resume
  `drawunloaded_reload_skipcycle` joins `reload@1_unload`.
- A sequence ends where the gun can fire: the export fails if one of its sounds plays past its last frame. A clip
  that keeps moving after both hands are at rest is trimmed in its source slot; there is no marker for it.

### Add a resume clip

Every gun with sound pieces already has its resume clips, so there is nothing to practice on: use this procedure
for a new gun, or for a gun that gets new sound pieces.

Check these gates before you start:

1. **A gun with no sound pieces needs a developer: stop.** A resume clip plays only sound pieces
   (`neo/sound/weapons/GUN/GUN_reload_*.wav`), and the sound script entries are a developer's job (Sound pieces). The
   Tachi and the MilSO have none. The step needs a sound piece for a later step too: a clip after the last step plays
   silent.
2. **Ask before you build one for a pistol.** The Kyla (a revolver) has a resume clip (see Reload resume for the Kyla).
   The Tachi and the MilSO (magazine pistols) have none: their phases files hold chamber rows only and no `"resume"`
   key, and a resume on them is untested. The Kyla has no step after `2_load`.
3. **A gun in a family needs none of it.** Its base gun authors the clips (Gun families).
4. **The step is a row of `reload` in the phases file** with no `"resume"` yet.

Valid targets today: none. Every gun with sound pieces has a clip after `1_unload` (`drawunloaded_reload`) and after
`2_load` (`drawtocycle_reload`), and a clip after `3_cycle` would play no sound. This procedure is for a new gun, or a
gun that gets sound pieces.

The clip is named `drawunloaded_reload` after `1_unload` and `drawunloaded_STEP_reload` after another step (such as
`drawunloaded_2_load_reload`); its slot is `drawunloaded` or `drawunloaded_STEP`.

Then, for a gun with sound pieces and a step STEP (such as `1_unload`):

1. In Blender, make the draw slot `drawunloaded` (for a step other than `1_unload`: `drawunloaded_STEP`). The clicks,
   in the scene `jinrai_GUN`, with the rig `jinrai_GUN_rig` selected:
   1. Open Dope Sheet > Action Editor. Pick the slot `draw` in the **Slot** dropdown (Working in Blender, step 2).
      Select all keys (A in the dope sheet) and copy them (Key > Copy, or Ctrl+C).
   2. Click the new-slot button next to the **Slot** dropdown and name the slot `drawunloaded`. It starts empty and
      is the active slot. Go to frame 0, then paste (Key > Paste, or Ctrl+V). The pasted keys are your start.
   3. Edit the poses until the draw ends in the unloaded hold. Keep a key on every bone on every frame (select all
      bones in Pose Mode and press I on each frame you change): an empty slot fails the export.
   4. Place the step marker `reload:STEP`, and `reload:STEP.join` if the join is elsewhere (Working in Blender, step 4).
   5. Match the pose at the end. Pick the `reload` slot and go to the join frame (the `.join` marker's frame, else the
      step marker's). In Pose Mode select all bones and pick Pose > Copy Pose. Pick `drawunloaded`, go to its **last**
      frame, pick Pose > Paste Pose, then key every bone (I). The export eases a gap up to 0.5 u / 2 deg over the
      last 3 frames; a larger gap prints `SEAM TOO FAR`.
   6. Save the file.

   The new-slot button, the slot dropdown, Pose > Copy Pose, Pose > Paste Pose and pressing I are the controls this
   file and the Viewmodel panel already name. The key copy and paste of clicks 1 and 2 are Blender's standard Dope Sheet
   commands and were not checked in the GUI for this file: if Paste does nothing, select the bones first or key every
   bone by hand as in click 3.
2. Make four text edits. CLIP is the clip name and SLOT the draw slot of step 1; SOUND is the folder of the gun's sound
   pieces (`zr68` for the ZR68C, see Sound pieces). The ZR68C files are the model to copy.
   - `jinrai_GUN/composites.txt`: add the line `CLIP SLOT reload@STEP-`, such as
     `drawunloaded_2_load_reload drawunloaded_2_load reload@2_load-`.
   - `jinrai_GUN/glued.qci`: add the clip's `$sequence` line:

     ```
     $sequence "CLIP" "../jinrai_GUN/anims/CLIP.smd" fps 30 fadein 0.20 fadeout 0.20 node "0"
     ```

   - Both team `.qc` files (`jinrai_GUN/` and `nsf_GUN/`): end each with `$include "../jinrai_GUN/glued.qci"` if the
     line is missing. Without it the clip is never compiled; `GLUED WARN` says so.
   - `neo/scripts/weapon_GUN_reload_phases.txt`: add `"resume" "CLIP"` after the `"ammo"` value on the `STEP` row of
     `reload`. Then add a table for the clip after the last table, with one row for each later step that has a sound
     piece. Each time is the placeholder `1.0`; the export sets it. For example, after `2_load`:

     ```
     		"CLIP"
     		{
     			"3_cycle" { "ammo" "1.0" "sound" "1.0" "sound_name" "weapon_SOUND.reload_cycle" }
     		}
     ```

   A new weapon also needs `#base "weapon_GUN_reload_phases.txt"` in its neo script (a developer). To undo these
   edits, run `git -C REPO_ROOT checkout -- FILE ...` with the four file names.
3. Place the sound markers the new rows name (`reload:STEP.sound`, see Markers and times) and check `sound_name` in the rows.
4. Export and compile (Exporting animations, Compiling models). Look for `COMPOSED CLIP` and read the warnings.
   - `EXPORT FAILED: ... names SLOT, which is no slot or earlier composite` means the slot is not in Blender yet: add
     the slot (step 1 above), key it, save and export again. The text files of step 2 stay.
   - `SEAM TOO FAR ...` names the slot, the marker and the frame: the last frame of the draw slot is not on the pose of
     `reload` at the join. Redo the pose match in step 1, save and export again.
   - `RESUME WARN ... has no wav` or `PHASES WARN` names the missing wav or row.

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
| Team, Variant | `TEAM nsf shown`, `GUN NAME shown` (status bar only) |
| Export gun | the export's own lines (`EXPORTED`, `PHASES`, `RESUME WARN`, `FAMILY`, `PACE`, `GLUED WARN`, `SEAM`, `READY`, `CLEANUP`, `Files to commit:`, `Nothing changed`), then one verdict line. A failed export also prints its other lines in the terminal |

The verdict of **Export gun** is the last line, so it is the status bar text. Success:
`EXPORT jinrai_tachi done (exit code 0)`. Failure: `EXPORT FAILED: ...` in the terminal and a red pop-up, then the
status bar reads `EXPORT jinrai_tachi FAILED (exit code 1)`. Read the `EXPORT FAILED:` line in the terminal for the
reason; it is the same text as in a command-line run. Lines of the checks that passed (`ROM CHECK ... no clamped pose`)
show too.

### Sound pieces

A glued clip cannot play the whole `reload` sound: it plays only the part that is still ahead. So each reload step
that makes noise has its own short wav, a sound piece, cut from the gun's whole reload sound (the file that the
`weapon_GUN.reload` entry of `game_sounds_weapons.txt` names).

1. Cut the pieces in an audio editor. The repo has no tool for it. Save 16-bit PCM wav like the existing pieces
   (stereo, 22050 Hz).
2. Name and place each piece `neo/sound/weapons/GUN/GUN_reload_STEP.wav`, such as `neo/sound/weapons/zr68/zr68_reload_load.wav`.
   A second sound of the same step adds its action: `zr68_reload_load_tap.wav`.
3. Place the marker `reload:STEP.sound` (and `.sound2`) on the frame where the sound first hits (Markers and times).
4. In the clip's table of the phases file, give the row `"sound"` and `"sound_name" "weapon_GUN.reload_STEP"`
   (`weapon_`, the sound folder name, a dot, then the wav name without the folder name and `.wav`). The export sets
   the time and measures the wav to check that the clip outlasts the sound. A row whose wav is missing prints
   `RESUME WARN ... has no wav at PATH`.

A developer must do one part: the sound script entries. Each piece needs an entry `weapon_GUN.reload_STEP` in
`game/neo/scripts/game_sounds_weapons.txt` of the neo repo, with `"wave" ")weapons/GUN/GUN_reload_STEP.wav"` (copy
`weapon_zr68.reload_load`). That file is not in neoAssets and the export does not read it. Without the entry the game
cannot play the piece. Ask a developer to add the entries when you hand over the wavs.

### Previewing the glued clips

To look at a glued clip, import its SMD from `jinrai_GUN/anims/` into the gun's scene with Source Tools.

## Supa-7 pump (`reloadpump`)

The Supa-7 scene `jinrai_shotgun` has one authored slot, `reloadpump` (f0-26). The game plays it in a reload that
starts with no round in the chamber: after the first shell goes in, the support hand racks the pump, then the
reload continues. The slot starts on the pose of `reloadinsert` f15 and ends on the pose of `reloadinsert` f0.

- `reloadpump` is a plain slot. It has no composite, no markers and no phases file.
- The export writes it to `jinrai_shotgun/anims/reloadpump.smd`. Export with `-- jinrai_shotgun`.
- `jinrai_shotgun/glued.qci` holds its `$sequence` line. Both team `.qc` files include that file, so the NSF model
  plays the same clip. Compile `jinrai_shotgun` and `nsf_shotgun`.
- The shipped Supa-7 clips (`reloadstart`, `reloadinsert`, `reloadend`, ...) are unchanged.

### Side-saddle rounds (bodygroups)

The four slug rounds on the Supa-7 side saddle are bodygroups, `saddle1` (nearest the muzzle) to `saddle4`, so the
game can hide them one at a time. `shotgun/viewmodel.qci` has the `$bodygroup` blocks: `body` is `reference.smd`,
and each `saddleN` is `saddleN.smd` or `blank`.

- `saddle1.smd` to `saddle4.smd` and the `reference.smd` of both teams (`jinrai_shotgun/`, `nsf_shotgun/`) have no
  source in `viewmodels.blend`. The export writes animations only, and the preview mesh in the scene still has the
  four rounds in one piece. No step here makes these files again.
- They were made one time by a script that is not in this repository. It read each team's `reference.smd`, found
  the four rounds (each is a separate mesh piece of 76 triangles on the material `fntac_matid2`), put them in
  order along the barrel, and moved each one to its own SMD with the same skeleton. All other lines of
  `reference.smd` stayed as they were.
- To change a round or the split, edit these SMD files (a text format), then compile `jinrai_shotgun` and
  `nsf_shotgun`. An animation export does not touch them.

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
3. The reload clips added here play only in a neo build that has the reload code, with the server cvar
   `sv_neo_reload_experimental` set to 1.
4. To keep the result, run the `cp` (Windows: `copy`) commands the compile printed: they copy the models that say
   `CHANGED` or `new` from the game directory's `models/weapons/` to neoAssets `neo/models/weapons/`. Commit them with
   the sources. The repo tracks the compiled models there. Copy only those: a compile of an unchanged gun differs from
   the repo copy by a few noise bytes that mean nothing. A change to a base gun's glued clip changes the compiled
   models of its family variants too (a ZR68C clip change shows `CHANGED` for the ZR68-S): copy those as well.

The CMake configure step of neo copies neoAssets files into `game/neo` and can replace models compiled there.
Compile again after a configure, or do step 4 first in the neoAssets checkout that the configure uses.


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
  the shipped clips only).
- `neo/modelsrc/weapons/GUN/viewmodel.qci`: the QC lines the two teams share.
- `neo/modelsrc/weapons/jinrai_GUN/composites.txt` and `glued.qci` (if the gun has glued clips): Jinrai project only.
  End both team `.qc` files with `$include "../jinrai_GUN/glued.qci"`. A variant of a gun family (same motion on
  the shared bones in its shipped `reload`) includes the base gun's file instead and gets no new slots.
- `neo/scripts/weapon_GUN_reload_phases.txt`: the phases file. Copy the ZR68C one and edit the sequences and steps.
- `neo/sound/weapons/GUN/GUN_<key>.wav`: one wav per sound entry.
- `neo/modelsrc/weapons/rom_spec.json`: once the shipped slots are in, run `rom_limits.py -- spec` and `apply`
  (Range-of-motion limits) so the new rigs get their limits.
- `neo/models/weapons/v_TEAM_GUN.*`: the compiled models.

Files in the neo repo:

- `game/neo/scripts/weapon_GUN.txt`: the weapon script. It needs only the line `#base "weapon_GUN_reload_phases.txt"`;
  a family variant names its base gun's file.
- `game/neo/scripts/game_sounds_weapons.txt`: one entry per sound, named `weapon_GUN.<key>` (for example
  `weapon_zr68.reload_load`), whose `"wave"` is `)weapons/GUN/GUN_<key>.wav`. The export does not read this file: it
  assumes the wav path from the entry name (`sound/weapons/GUN/GUN_<key>.wav` in neoAssets) to measure the sound's length.
- The game uses the phases only while the server cvar `sv_neo_reload_experimental` is 1.
