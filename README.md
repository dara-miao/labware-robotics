# Labware robotics

An SO-101 arm in MuJoCo picks a capped 4 mL vial out of a rack, carries it, and seats it in a holder.

[![The SO-101 picks a capped 4 mL vial from the rack and seats it in the holder](docs/demo.gif)](docs/demo.mp4)

The nominal pick. The vial starts in the rack and ends seated in the holder. Click for the full video.

![The lab bench, from the room, wide, bench, and top cameras](docs/scene.gif)

The sim environment. The same bench from the room, wide, bench, and top cameras.

![The vial bench inspector playing the pick and showing the seated result](docs/inspector.gif)

The inspector page. Play runs the pick, and the panels show the contact, the seat check, and the label.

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

The drawn rack and holder are the shapes that collide. Each hole is open, so the vial has to enter through that opening. Sizes and friction values are marked sourced, borrowed, or assumed in [docs/RESEARCH.md](docs/RESEARCH.md). Each experiment is written on its own in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md). Decisions and dated notes are in [docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md).

The same pick and place is planned later on a real SO-101, with the same vial, rack, and holder. The simulated labels are the comparison for those real attempts.

## Current result

A scripted motion seats the vial when the place target is the holder centre. After release, the vial stays in the holder, upright. The deepest contact on that run is 0.87 mm, and the peak vial force is 0.88 N.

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

That batch ends with 1 seated, 3 tilted, and 3 rim. The centered place works. A 3 mm place error does not. The three tilted results sink 5 mm to 6 mm into the bench. Peak vial force on this batch stays between 0.88 N and 2.88 N. A failed seat in this batch is not always a shallow contact.

The seven place-offset labels stay the same on a repeat, on a 0.001 mm start nudge, and after a visual-only color change. The centered seat also stays seated when the wall shape changes. Several failed-place labels change with the wall shape, so those labels belong to the current boxes.

The grasp is the narrow part of the motion. A 0.5 mm grasp offset, 1 mm of target noise, or a 0.1 mm start nudge loses the vial.

## Experiments

Each run uses the same scripted pick. One setting changes, and the seat check and the contact reading stay the same. A seat is kept as a clean result only when the contact guardrail stays quiet. Each experiment below has its own question, held settings, result, reading, and limit in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

| Experiment | What changed | Finding |
| --- | --- | --- |
| 1. Nominal pick | Nothing | The centered pick seats. Deepest contact 0.87 mm. Peak vial force 0.88 N. |
| 2. Place-offset batch | Place target shifted by 3 mm or 6 mm | 1 seated, 3 tilted, and 3 rim. The tilted results sink 5 mm to 6 mm into the bench. |
| 3. Collision openings | The rack and holder openings | Holder 8.25 mm to 8.42 mm. Rack 8.51 mm to 8.81 mm. Both holes are open and the walls are closed. |
| 4. Matched repeats | The same seven place offsets, run twice | All seven labels stay the same. |
| 5. Noise floor | Vial start nudged by 0.001 mm | All seven labels stay the same. A 0.1 mm nudge drops the vial. |
| 6. Negative control | Recolor a drawn bottle that does not collide | All seven labels stay the same. |
| 7. Wall shape | More boxes, capsules, or spheres | The centered seat stays seated. One to three failed-place labels change. |
| 8. Tipped-vial bench contact | Timestep and bench stiffness | A smaller timestep and a stiffer bench still leave the tip deeper than 1.5 mm. |
| 9. Assumed-number sweep | Grasp, place, friction, gripper close, vial diameter, holder hole | The grasp is narrow. A 0.5 mm grasp offset slips. Closing past 0.12 rad drops or slips the vial. A 7.60 mm holder hole tips the vial. A 14.0 mm vial slips. A 15.5 mm vial drops in the carry. |
| 10. Contact and solver | Timestep, iterations, stiffness, friction cone, no-slip | The centered seat survives a smaller timestep and more iterations. Stiff contact, soft contact, an elliptic cone, and no-slip iterations change the result. |
| 11. Label stability | The seven place offsets at other timesteps | The seven labels stay the same. A 1 mm place offset in x tilts at the default timestep and seats at 0.5 ms. |
| 12. Pose noise | Grasp and place targets shifted by up to 5 mm, three seeds | 1 mm, 2 mm, and 3 mm slip on the lift. At 5 mm, two seeds slip and one misses. |
| 13. Lead-in holder | An open 10.5 mm mouth above the 8.25 mm hole | The batch becomes 4 seated and 3 tilted. Those four seats press more than 1.5 mm. |
| 14. Recovery | One regrasp after a failed place | A rim vial can be seated on the retry. The recovered seats press more than 1.5 mm. |
| 15. Domain randomization | Mass, friction, delay, pose, camera, and light | One of eight episodes seats. |
| 16. System identification | Replay a lift and a drop | Lift height does not pick one vial friction. The drop matches a 0.02 s contact. |
| 17. Privileged and sensor views | Exact pose versus a noisy pose | On the nominal seat, the two seat checks agree. |
| 18. Sim to real | Real SO-101 attempts | Waiting for real runs. |
| 19. Cube slide and drag | Heading, friction cone, and timestep | A 15° pyramidal slide finishes 11.52° off. The elliptic cone keeps that slide within 0.10°. |
| 20. Twenty centered repeats | The same centered pick, 20 times | All 20 seat. Pose, force, and depth stay the same. |
| 21. Gaussian place error | Place target shifted by σ = 1 mm or 2 mm, 60 trials | 49 of 60 seat at 1 mm. 18 of 60 seat at 2 mm. |
| 22. Contact randomization | Stiffness and friction drawn over 30 insertions | 14 of 30 seat at 1 mm place error. |
| 23. Grasp close and lift | Closed gripper from 0.14 rad to 0.10 rad | Only 0.12 rad seats. |
| 24. Held search | 2.5 mm search after a missed place | The search seats the +2 mm x place and the +3 mm y rim. Both seats press more than 1.5 mm. |

The later runs use published checks as the method, then record this scene. A cube slide and a cube drag check the contact solver ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)). Twenty repeats check whether the centered pick stays the same ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)). A 60-trial Gaussian place error checks insertion under 1 mm and 2 mm uncertainty ([Van Wyk et al., 2018](https://doi.org/10.1109/TRO.2018.2791591)). A held 2.5 mm search checks whether a missed place can still be inserted before release ([Butterworth et al., 2023](https://arxiv.org/abs/2307.00671)). A simulated contact can still disagree with a real arm, so the comparison stays open until the SO-101 runs exist.

The limits are assumed pass/fail cutoffs, and no real attempt yet. Most of the earlier settings were run once. The place batch was repeated for the matched-repeat, noise-floor, and negative-control checks. Pose noise used three seeds. Randomization used eight episodes. The Gaussian place-error sets used 60 trials. The contact-randomization set used 30 trials.

To repeat the runs:

```bash
.venv/bin/python scripts/run_experiments.py
.venv/bin/python scripts/run_sweep.py
.venv/bin/python scripts/run_contact_checks.py
```

The real measurement list is in [docs/MEASUREMENT_SHEET.md](docs/MEASUREMENT_SHEET.md).

## What comes next

- Reduce the deep bench contact on a tipped vial without changing the nominal seat. A smaller timestep does not remove that contact, and a stiffer bench still leaves it deeper than 1.5 mm.
- Keep the failed-place labels tied to the current wall shape. A 32-box wall keeps the centered seat and changes one label.
- Repeat the same task on a real SO-101 and compare the failures.

Liquid, powder, pipetting, uncapping, and a trained policy are outside the current work.

## Open the inspector

GitHub can show the demo GIF on this page. Clicking it opens the full video. The live inspector runs on the computer that starts it. `http://127.0.0.1:8765` opens only in a browser on that same computer.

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
.venv/bin/python scripts/run_contact_checks.py
```

`run_pick.py` prints the nominal place. `run_trials.py` prints one line per offset, the label, and the deepest contact. `run_checks.py` measures the rack and holder openings and checks the nominal contacts. `run_sweep.py` repeats the pick while changing the grasp offset, the place offset, the vial friction, the closed gripper command, the vial diameter, and the holder hole. `run_contact_checks.py` runs the cube slide, the cube drag, the 20 centered repeats, the Gaussian insertion sets, the grasp-close lift, and the held search.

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
