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

- Reduce the deep bench contact on a tipped vial without changing the nominal seat. A smaller timestep does not remove that contact, and a stiffer bench still leaves it deeper than 1.5 mm.
- Keep the failed-place labels tied to the current wall shape. A 32-box wall keeps the centered seat and changes one label.
- Repeat the same task on a real SO-101 and compare the failures.

Liquid, powder, pipetting, uncapping, and a trained policy are outside the current work.

## Open the inspector

GitHub can show the demo video on this page. The live inspector runs on the computer that starts it. `http://127.0.0.1:8765` opens only in a browser on that same computer.

The viewer shows four panels. Contact says whether the deepest touch stays within 1.5 mm, whether the peak vial force stays within 20 N, and whether the vial gains energy after release. The success check shows the hole, the upright pose, and the release. The label says which stage broke: grasp, lift, carry, place, release, or done. The sim-to-real panel uses that same seat check and waits for real runs. Which of those numbers are sourced, borrowed, assumed, simulated, or sample values is listed in [docs/RESEARCH.md](docs/RESEARCH.md).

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

Each run uses the same scripted pick. One setting changes, and the seat check and the contact reading stay the same. A seat is kept as a clean result only when the contact guardrail stays quiet. The full tables, the limits, and the papers used to check the method are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

| Experiment | What changed | Finding |
| --- | --- | --- |
| Nominal pick | Nothing | The centered pick seats. The deepest contact is 0.87 mm, between the rack floor and the vial body. The peak vial force is 0.88 N. |
| Place-offset batch | Place target shifted by 3 mm or 6 mm | 1 seated, 3 tilted, and 3 rim. A 3 mm place error does not seat. The tilted results sink 5 mm to 6 mm into the bench. Peak vial force stays between 0.88 N and 2.88 N. |
| Collision check | The rack and holder openings | Holder 8.25 mm to 8.42 mm. Rack 8.51 mm to 8.81 mm. Both holes are open and the walls are closed. |
| Matched repeats | The same seven place offsets, run twice | All seven labels stay the same. |
| Noise floor | Vial start nudged by 0.001 mm | All seven labels stay the same. A 0.1 mm nudge drops the vial. |
| Negative control | Recolor a drawn bottle that does not collide | All seven labels stay the same. |
| Wall shape | Rebuild the rack and holder walls as more boxes, capsules, or spheres | The centered seat stays seated. One to three failed-place labels change. The scene keeps the current boxes. |
| Assumed-number sweep | Grasp offset, place offset, friction, gripper close, vial diameter, holder hole | The grasp is narrow. A 0.5 mm grasp offset slips. Closing past 0.12 rad drops or slips the vial. A 7.60 mm holder hole tips the vial. A 14.0 mm vial slips. A 15.5 mm vial drops in the carry. |
| Contact and solver | Timestep, solver iterations, contact stiffness, friction cone, no-slip iterations | The centered seat survives a smaller timestep and more iterations. Stiff contact, soft contact, an elliptic cone, and no-slip iterations change the result. |
| Label stability | The seven place offsets, repeated at other timesteps | The seven labels stay the same. A 1 mm place offset in x tilts at the default timestep and seats at 0.5 ms. |
| Pose noise | Grasp and place targets shifted by up to 5 mm, three seeds | 1 mm, 2 mm, and 3 mm slip on the lift. At 5 mm, two seeds slip and one misses. Place noise alone at 1 mm still seated. |
| Lead-in holder | An open 10.5 mm mouth above the 8.25 mm hole | The batch becomes 4 seated and 3 tilted. Those four seats all press more than 1.5 mm. |
| Recovery | One regrasp after a failed place | A rim vial can be seated on the retry. A tipped vial drops. The recovered seats press more than 1.5 mm. |
| Domain randomization | Mass, friction, damping, delay, pose, camera, and light, eight episodes | One episode seats. Four drop. Three tip. A 2 mm rack shift alone still seats. |
| System identification | Replay a lift and a drop while changing friction or contact time | Lift height matches vial friction from 0.3 to 0.75, so that recording does not pick one friction. The drop matches a 0.02 s contact. Both recordings come from this simulator. |
| Privileged and sensor views | Exact pose and contact force, versus joints and a noisy pose | Both views use the same seat check. On the nominal seat they agree. |
| Sim to real | Real SO-101 attempts | Waiting for real runs. |

The method follows a few published checks. Contact results can change with the solver and the timestep, so those settings were varied on purpose ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)). A simulated contact can still disagree with a real arm, so the comparison stays open until the SO-101 runs exist ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)). Randomizing mass, friction, delay, and pose is a robustness check here, after the one-at-a-time sweep had already shown which numbers move the seat ([Muratore et al., 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9038844/)).

The limits are small sample counts, assumed pass/fail cutoffs, and no real attempt yet. Most settings were run once. The place batch was repeated for the matched-repeat, noise-floor, and negative-control checks. Pose noise used three seeds. Randomization used eight episodes. Failed-place labels can change when the wall shape changes.

To repeat the runs:

```bash
.venv/bin/python scripts/run_experiments.py
.venv/bin/python scripts/run_sweep.py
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
