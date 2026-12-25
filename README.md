# Labware robotics

An SO-101 arm in MuJoCo picks a capped 4 mL vial out of a rack, carries it, and seats it in a holder.

![The SO-101 picks the vial from the rack and seats it in the holder](docs/demo.gif)

The [video](docs/demo.mp4) is the same nominal pick. The vial starts in the rack and ends seated in the holder.

## Research question

When the vial does not end seated, was that a real contact failure, or a mistake in the shapes the simulator uses for contact? Which uncertain numbers decide whether the vial seats?

A place counts as seated only when all three are true:

- the vial is down in the holder hole
- the vial is upright
- the vial is still there after the gripper opens and the arm moves away

## Why the result is labeled

A failed place can come from the grasp, the carry, or the contact between the vial and the holder. One success flag does not say which of those happened. Each attempt is labeled from the motion and from the vial's state after release.

| Label | Meaning |
| --- | --- |
| seated | In the hole, upright, and the gripper is clear |
| missed | The gripper never touched the vial |
| slipped | The gripper touched the vial, and the vial was not lifted |
| dropped | The vial was lifted, then lost before the place finished |
| rim | The vial ended near the holder, and it is not seated |
| tilted | The vial is not upright after release |
| unseated | The place failed in another way |

The drawn rack and holder are the shapes that collide. Each hole is open, so the vial has to enter through that opening. Sizes and friction values are marked sourced, borrowed, or assumed in [docs/RESEARCH.md](docs/RESEARCH.md). Decisions, experiments, and notes are in [docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md).

The same pick and place is planned later on a real SO-101, with the same vial, rack, and holder. The simulated labels are the comparison for those real attempts.

## Current result

A scripted motion seats the vial when the place target is the holder centre. After release, the vial stays in the holder, upright.

The same motion is then repeated with the place target shifted by a few millimetres.

| Place offset | Result |
| --- | --- |
| none | seated |
| +3 mm in x | tilted |
| −3 mm in x | tilted |
| +3 mm in y | rim |
| −3 mm in y | tilted |
| +6 mm in x | rim |
| +6 mm in y | rim |

That batch ends with 1 seated, 3 tilted, and 3 rim. The centered place works. A 3 mm place error does not.

The centered seat and the two 6 mm rim results stay within 0.87 mm of contact penetration. The three tilted results sink 5 mm to 6 mm into the bench during the fall. The +3 mm y rim reaches 1.57 mm between a pad and the vial. A failed seat in this batch is not always a shallow contact.

The holder opening measures 8.25 mm to 8.42 mm, and the rack opening measures 8.51 mm to 8.81 mm. Both walls are closed around the hole. On the nominal pick, the deepest contact is 0.87 mm, and the vial touches only the pads, the rack, and the holder.

A sweep of the assumed numbers shows a narrow grasp. A grasp offset of 0.5 mm slips. Closing the gripper past 0.12 rad drops or slips the vial. Vial friction from 0.3 to 0.9 still seats the centered place. With the 15 mm vial, a holder hole of 7.60 mm tips the vial, and holes from 7.80 mm to 9.00 mm still seat. A 14.0 mm vial slips on the lift. A 15.5 mm vial lifts, then drops during the carry. Some seated runs, and several failed runs, include contact deeper than 1.5 mm. Those contacts are logged with the labels in [docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md).

## What comes next

- Reduce the deep bench contact on a tipped vial without changing the nominal seat.
- Repeat the same task on a real SO-101 and compare the failures.

Liquid, powder, pipetting, uncapping, and a trained policy are outside the current work.

## Open the inspector

GitHub can show the demo video on this page. The live inspector runs on the computer that starts it. `http://127.0.0.1:8765` opens only in a browser on that same computer.

The viewer shows four panels. Contact says whether the deepest touch stays within 1.5 mm. The success check shows the hole, the upright pose, and the release. The label says which stage broke: grasp, lift, carry, place, release, or done. The sim-to-real panel uses that same seat check and waits for real runs. Which of those numbers are sourced, borrowed, assumed, simulated, or sample values is listed in [docs/RESEARCH.md](docs/RESEARCH.md).

Clone the repository and enter that folder. These commands fail if they are run from the home folder.

```bash
git clone https://github.com/dara-miao/labware-robotics.git
cd labware-robotics
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python scripts/inspect_app.py
```

Leave that last command running, then open [http://127.0.0.1:8765](http://127.0.0.1:8765) in a browser on the same computer. If the repository is already cloned, start with `cd` into that folder.

On macOS, the MuJoCo window is:

```bash
.venv/bin/mjpython scripts/view.py
```

Keys: `1` contact, `2` success check, `3` failure label, `4` sim to real, `P` start pick-and-place, `F` funnel nest, `N` pose error, `D` randomize, `R` reset. The browser inspector plays the pick-and-place from the run button. Randomize changes the scene, and the run button starts the motion after that. Pose error can be set from 0 mm to 5 mm. The funnel nest is the holder with the wider mouth. The sun and moon control in the top right switches light mode and dark mode.

## Experiments

The measured runs are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md). The short version:

- The centered seat stays seated at a smaller timestep and with more solver iterations. A stiffer contact, a softer contact, an elliptic friction cone, and extra no-slip iterations change that seat.
- The seven place-offset labels stay the same at timesteps 0.002, 0.001, and 0.0005. A 1 mm place offset in x still depends on the timestep.
- A 1 mm error in the grasp and place targets slips the vial on the lift. With the place target alone, a 1 mm draw still seated.
- An open lead-in above the holder turns four of the seven place offsets into seats. Those four seats all press more than 1.5 mm into the holder or the pad. The lower hole stays open.
- One recovery motion seats a vial left on the rim. Those recovered seats also press more than 1.5 mm into the holder floor. The retry does not seat a vial that has already tipped.
- Eight randomized episodes, covering mass, friction, damping, actuator delay, and pose, seat one vial.
- The lift recording matches vial friction from 0.3 to 0.75. A drop into the holder identifies the contact time constant as 0.02 s.
- The privileged view includes contact force. The sensor view uses joint positions and a noisy pose. Both use the same seat check.

To repeat the runs:

```bash
.venv/bin/python scripts/run_experiments.py
```

The real measurement list is in [docs/MEASUREMENT_SHEET.md](docs/MEASUREMENT_SHEET.md).

## Run it

Python 3.10 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python scripts/run_pick.py
.venv/bin/python scripts/run_trials.py
.venv/bin/python scripts/run_checks.py
.venv/bin/python scripts/run_sweep.py
```

`run_pick.py` prints the nominal place. `run_trials.py` prints one line per offset, the label, and the deepest contact. `run_checks.py` measures the rack and holder openings and checks the nominal contacts. `run_sweep.py` repeats the pick while changing the grasp offset, the place offset, the vial friction, the closed gripper command, the vial diameter, and the holder hole.

To save a picture of the scene:

```bash
.venv/bin/python scripts/render_scene.py
```

That script saves the bench, wide, room, and top views. It needs an OpenGL context. If the picture cannot be saved, the tests still check that the scene loads and the vial settles in the rack.

To record the demo again:

```bash
.venv/bin/python scripts/record_demo.py
ffmpeg -framerate 24 -i artifacts/demo_frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart docs/demo.mp4
ffmpeg -framerate 24 -i artifacts/demo_frames/frame_%04d.png -vf "fps=12,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer" docs/demo.gif
```

To open the viewer on macOS:

```bash
.venv/bin/mjpython scripts/view.py
```

## Scene

- Arm: SO-101 follower from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100), Apache 2.0, stored under `models/so101`.
- Vial: 4 mL, 15 mm outer diameter, 45 mm capped height.
- Rack and holder: open wells. The drawn walls and floors collide.
- Bench: a light lab table with white cabinets, a backsplash, a vinyl floor, walls, a window, a shelf, and a hood. The contact surface is the table top. Reagent bottles, a wash bottle, a flask, a tip box, a well plate, a tray, a pipette, a notebook, and the arm cable sit off the pick path. They are drawn only, and they do not collide.
- Rack and holder holes stay open. The table, walls, and props do not cover those holes.
- Grasp: the jaw meshes are drawn. Contact uses two small pads on the jaws. The raw jaw meshes slipped on the vial and sank into it.

Code for the grasp, the scripted motion, the trial labels, the collision check, and the sweep is in `vial_bench/`. The scene file is `models/scene.xml`.

## License

The code in this repository is MIT. The SO-101 model files keep their Apache 2.0 license.
