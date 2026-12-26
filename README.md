# Labware robotics

A MuJoCo simulation of an SO-101 arm seating a capped laboratory vial, built to study one question:

**When a vial does not end seated, is that a contact failure, or a mistake in the shapes the simulator uses for contact, and which uncertain numbers decide the seat?**

[![The SO-101 picks a capped 4 mL vial from the rack and seats it in the holder](docs/demo.gif)](docs/demo.mp4)

The nominal pick, starting with the arm above the rack. The vial ends seated in the holder. Click for the full video.

![The lab bench from the room, wide, bench, and top cameras](docs/scene.gif)

The scene used for every run, from the room, wide, bench, and top cameras.

![The inspector playing the pick and reporting the seated result](docs/inspector.gif)

The inspector. Play runs the pick from the clean approach. The panels report contact, the seat check, and the label.

**Status:** simulation only. The pick is scripted, and no real SO-101 run has been compared yet.

## Quick start

Python 3.11 or newer.

```bash
git clone https://github.com/dara-miao/labware-robotics.git
cd labware-robotics
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python scripts/run_pick.py
```

`run_pick.py` runs the nominal pick and prints `seated: True`.

To watch it, start the inspector and open [http://127.0.0.1:8765](http://127.0.0.1:8765) on the same computer:

```bash
.venv/bin/python scripts/inspect_app.py
```

Press play to run the pick. Pose error shifts the grasp and place targets by up to 5 mm. Funnel nest switches to the holder with the wider mouth. Randomize changes the scene for the next run.

On macOS, the same scene opens in the MuJoCo viewer with `.venv/bin/mjpython scripts/view.py`. Its keys are `1` contact, `2` success check, `3` failure label, `4` sim to real, `P` start pick-and-place, `F` funnel nest, `N` 2 mm pose noise, `D` randomize, and `R` reset.

| Command | What it does |
| --- | --- |
| `.venv/bin/python scripts/run_trials.py` | The seven place offsets, with the label and deepest contact |
| `.venv/bin/python scripts/run_checks.py` | The rack and holder openings, and the nominal contacts |
| `.venv/bin/python scripts/run_sweep.py` | The assumed-number sweep |
| `.venv/bin/python scripts/run_experiments.py` | Experiments 1, 4 to 7, and 10 to 18 |
| `.venv/bin/python scripts/run_contact_checks.py` | Experiments 19 to 24 |
| `.venv/bin/python -m pytest` | The test suite |

## Why this project

A laboratory pick looks simple until the vial has to enter a hole that is only a little wider than the vial itself. A miss can come from the grasp, the carry, or the contact between the vial and the holder. A single success flag does not say which of those happened, and a seated label can still hide a contact the arm could not have produced.

I built this scene to score that move before adding liquids, a learned policy, or the real arm. The same vial, rack, holder, and SO-101 are planned for a later real run. Until those runs exist, the simulated labels are the record, and they are also the comparison those real attempts will use.

## The model

- **The arm.** An SO-101 follower from TheRobotStudio/SO-ARM100. The official jaw meshes are kept for the picture. Their contact slipped on the vial and penetrated it, so the grasp uses two sphere pads of 4 mm radius.
- **The vial.** A capped 4 mL vial, 15 mm outer diameter and 45 mm capped height, from the Chemglass and Wheaton listings. Cap diameter, cap height, and mass are borrowed or assumed, and are listed in the research notes.
- **The rack and holder.** Open wells. The drawn walls are the shapes that collide. The holder hole radius is 8.25 mm and the rack well radius is 8.5 mm. Both sizes are assumed.
- **The controller.** A scripted motion: move above the rack, lower, close, lift, carry, lower, open, and retreat. There is no trained policy in this version.
- **The trial harness.** Each attempt is labeled from the motion and from the vial after release.

A place is seated only when all three are true:

- the vial is down in the holder hole
- the vial is upright
- the vial is still there after the gripper opens and the arm moves away

| Label | Meaning |
| --- | --- |
| seated | In the hole, upright, and the gripper is clear |
| missed | The gripper never touched the vial |
| slipped | The gripper touched the vial, and the vial was not lifted |
| dropped | The vial was lifted, then lost before the place finished |
| rim | The vial ended near the holder, and it is not seated |
| tilted | The vial is not upright after release |
| unseated | The place failed in another way |

Every size used in the scene is marked sourced, borrowed, or assumed in [docs/RESEARCH.md](docs/RESEARCH.md).

## Collision geometry

A physics engine does not collide the detailed meshes it draws. Each body has separate collision geometry, and that geometry is the surface the solver uses. If a visual cylinder covers a hole, the picture can show a closed tube while the contact hole is hidden. That cover was removed. The rack well and the holder cup are now the same geoms that collide.

MuJoCo collides convex shapes. A hollow cup has to be built from convex pieces. The holder wall is 16 box segments and the rack wall is 12. Those seams are a modelling choice, so a failed-place label from this scene belongs to this wall shape until the wall is changed and the batch is run again.

The contact surface is an invisible plane at the table top. The drawn table, walls, and side props do not collide, and they do not cover the rack or holder holes.

## Seat check and guardrail

The hole window is a horizontal error under 4 mm and a vial height between 1 mm and 10 mm. Upright means the vial axis score is above 0.95, about 18 degrees from vertical. Those two cutoffs are project rules.

The guardrail runs on every attempt. It flags an unstable step, penetration deeper than 1.5 mm, a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, a vial touch with an arm geom other than the two pads, and a vial below the bench. A seated label is kept as a clean contact only when those checks stay quiet. The 1.5 mm, 20 N, and 0.05 J/kg limits are project rules. MuJoCo does not define them.

On the nominal pick the vial seats. The deepest contact is 0.87 mm, between the rack floor and the vial body. The peak vial force is 0.88 N. The guardrail does not flag that run.

## Experiments

Each experiment changes one setting and reruns the same scripted pick, except the domain-randomization batch, which draws several numbers together. The seat check and the guardrail stay the same. Most of the earlier settings were run once. A count from one run is a result of that run. The later insertion sets use 20, 30, or 60 trials, with a Wilson 95% interval on the seated count.

The full record for each experiment, including the held settings, the table, the discussion, and the limit, is in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

| Experiment | What changed | Finding |
| --- | --- | --- |
| 1. Nominal pick | Nothing | The centered pick seats. Deepest contact 0.87 mm. Peak vial force 0.88 N. |
| 2. Place-offset batch | Place target shifted by 3 mm or 6 mm | 1 seated, 3 tilted, and 3 rim. The tilted results sink 5.20 mm to 6.00 mm into the bench. |
| 3. Collision openings | The rack and holder openings | Holder 8.25 mm to 8.42 mm. Rack 8.51 mm to 8.81 mm. Both holes are open and the walls are closed. |
| 4. Matched repeats | The same seven place offsets, run twice | All seven labels stay the same. |
| 5. Noise floor | Vial start nudged by 0.001 mm | All seven labels stay the same. A 0.1 mm nudge drops the vial. |
| 6. Negative control | Recolor a drawn bottle that does not collide | All seven labels stay the same. |
| 7. Wall shape | More boxes, capsules, or spheres | The centered seat stays seated. One to three failed-place labels change. |
| 8. Tipped-vial bench contact | Timestep and bench stiffness | A smaller timestep and a stiffer bench still leave the tip deeper than 1.5 mm. |
| 9. Assumed-number sweep | Grasp, place, friction, gripper close, vial diameter, holder hole | The grasp is narrow. A 0.5 mm grasp offset slips. Closing past 0.12 rad drops or slips the vial. A 7.60 mm holder hole tips the vial. A 14.0 mm vial slips. A 15.5 mm vial drops in the carry. |
| 10. Contact and solver | Timestep, iterations, stiffness, friction cone, no-slip | The centered seat survives a smaller timestep and more iterations. Stiff contact, soft contact, an elliptic cone, and no-slip iterations change the result. |
| 11. Label stability | The seven place offsets at other timesteps | The seven labels stay the same. A 1 mm place offset in x tilts at 2 ms and seats at 0.5 ms. |
| 12. Pose noise | Grasp and place targets shifted by up to 5 mm, three seeds | 1 mm, 2 mm, and 3 mm slip on the lift. At 5 mm, two seeds slip and one misses. |
| 13. Lead-in holder | An open 10.5 mm mouth above the 8.25 mm hole | The batch becomes 4 seated and 3 tilted. Those four seats press more than 1.5 mm. |
| 14. Recovery | One regrasp after a failed place | A rim vial can be seated on the retry. The recovered seats press more than 1.5 mm. |
| 15. Domain randomization | Mass, friction, delay, pose, camera, and light | One of eight episodes seats. |
| 16. System identification | Replay a lift and a drop | Lift height does not pick one vial friction. The drop matches a 0.02 s contact. |
| 17. Privileged and sensor views | Exact pose versus a noisy pose | On the nominal seat, the two seat checks agree. |
| 18. Sim to real | Real SO-101 attempts | Waiting for real runs. |
| 19. Cube slide and drag | Heading, friction cone, and timestep | A 15° pyramidal slide finishes 11.52° off. The elliptic cone keeps the slides within 0.13°. |
| 20. Twenty centered repeats | The same centered pick, 20 times | All 20 seat. Pose, force, and depth stay the same. |
| 21. Gaussian place error | Place target shifted by σ = 1 mm or 2 mm, 60 trials | 49 of 60 seat at 1 mm, and 39 of those seats stay inside the guardrail. 18 of 60 seat at 2 mm, and 13 of those seats stay inside the guardrail. |
| 22. Contact randomization | Stiffness and friction drawn over 30 insertions | 14 of 30 seat at 1 mm place error. Seven of those seats stay inside the guardrail. |
| 23. Grasp close and lift | Closed gripper from 0.14 rad to 0.10 rad | Only 0.12 rad seats. |
| 24. Held search | 2.5 mm search after a missed place | The search seats the +2 mm x place and the +3 mm y rim. Both seats press more than 1.5 mm. |

The later runs use published checks as the method, then record this scene. A cube slide and a cube drag check the contact solver ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)). Twenty repeats check whether the centered pick stays the same ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)). A 60-trial Gaussian place error checks insertion under 1 mm and 2 mm uncertainty ([Van Wyk et al., 2018](https://doi.org/10.1109/TRO.2018.2791591)). A held 2.5 mm search checks whether a missed place can still be inserted before release ([Butterworth et al., 2023](https://arxiv.org/abs/2307.00671)).

The commands that repeat these runs are in [Quick start](#quick-start).

## Results

The centered place seats. The same motion with the place target shifted by 3 mm or 6 mm ends with 1 seated, 3 tilted, and 3 rim.

| Place offset | Result |
| --- | --- |
| none | seated |
| +3 mm in x | tilted |
| −3 mm in x | tilted |
| +3 mm in y | rim |
| −3 mm in y | tilted |
| +6 mm in x | rim |
| +6 mm in y | rim |

1. **The centered seat is repeatable in this simulator.** Twenty repeats all seat, with the same pose, 0.880 N peak vial force, and 0.87 mm deepest contact. The seven place-offset labels stay the same on a second run, on a 0.001 mm start nudge, and after a visual-only color change.
2. **The grasp is the narrow part of the motion.** A 0.5 mm grasp offset slips. A 1 mm target error slips on the lift. Closing the gripper past 0.12 rad drops or slips the vial. Only the 0.12 rad close seats in the close-command sweep. A 0.1 mm start nudge also drops the vial.
3. **A small place error is enough to lose the seat.** In the default batch, a 3 mm place error does not seat. With the grasp held centered, a Gaussian place error of 1 mm seats 49 of 60 trials. A 2 mm error seats 18 of 60. The trusted-seat counts are 39 and 13.
4. **A seated label is not always a clean contact.** The lead-in holder raises the place batch from 1 seated to 4 seated, and all four of those seats press more than 1.5 mm. The recovered seats from the held search do the same.
5. **Failed-place labels depend on the wall shape.** The centered seat stays seated when the walls are rebuilt. One to three failed-place labels change. The scene keeps the current boxes.
6. **The default contact solver does not keep a diagonal slide on its heading.** On a separate cube scene, a 15° pyramidal slide finishes 11.52° off. The elliptic cone keeps those slides within 0.13°.

The three tilted results in the place-offset batch sink 5.20 mm, 6.00 mm, and 5.54 mm into the bench. Peak vial force on that batch stays between 0.88 N and 2.88 N. The untrustworthy labels on that batch are penetrations deeper than 1.5 mm. The force and energy limits do not fire.

## Reproducibility

Contact results depend on the MuJoCo version, so `pyproject.toml` pins `mujoco==4.2.0`. Across the releases tried from 3.3.7 to 4.2.0, the seven place-offset labels change, and the centered pick is dropped on 3.3.7 through 3.7.0 and tilts on 3.11.0 and 3.12.0.

The numbers in this README are the original record. A clean install on Linux x86-64 with MuJoCo 4.2.0 gave the same seven place-offset labels and the same main findings, with different exact counts:

| Check | Original record | Clean install |
| --- | --- | --- |
| Centered pick, 20 repeats | 20 seated, 0.87 mm, 0.880 N | 20 seated, 0.87 mm, 0.874 N |
| Place batch | 1 seated, 3 tilted, 3 rim | the same labels |
| Depth of the three tilts | 5.20, 6.00, 5.54 mm | 6.24, 5.76, 6.16 mm |
| Gaussian place error, 1 mm | 49 of 60, 39 trusted | 51 of 60, 43 trusted |
| Gaussian place error, 2 mm | 18 of 60, 13 trusted | 21 of 60, 13 trusted |
| Contact randomization | 14 of 30 | 12 of 30 |
| Domain randomization | 1 of 8 | 3 of 8 |
| Place labels at other timesteps | all 7 unchanged | 6 of 7 unchanged |
| 15° cube slide, pyramidal cone | 11.52° off | 11.52° off |

Read the counts as a range. The centered seat, the narrow grasp, and the loss of the seat with place error hold in both. Single failed-place labels and exact depths do not always carry over.

## What these runs support

- Score the seat after release, and label the stage that broke.
- Keep the drawn hole and the colliding hole the same shape.
- Run the guardrail on every attempt. A better seat count can still include a deep contact.
- Measure a noise floor and a negative control before treating an unchanged label as evidence.
- Treat assumed sizes, friction, and grasp numbers as measurements with a range, and sweep them.
- Keep the real-arm comparison open until the SO-101 runs exist.

## Limitations

This is simulation only. No real SO-101 attempt has been compared yet. The motion is scripted. The holder, rack, pads, and several friction and mass values are assumed. Most of the earlier settings were run once. The Gaussian place-error sets used one seed. The contact-randomization set used 30 trials and one seed. A simulated contact can still disagree with a real arm even when the commanded motion is the same.

The deep bench contact on a tipped vial is still open. A smaller timestep does not remove it, and a stiffer bench still leaves it deeper than 1.5 mm. Failed-place labels stay tied to the current wall shape.

Liquid, powder, pipetting, uncapping, and a trained policy are outside the current work.

## More

- [Experiments](docs/EXPERIMENTS.md): each run, with the question, the held settings, the result, the discussion, and the limit.
- [Research notes](docs/RESEARCH.md): every scene number, marked sourced, borrowed, assumed, or simulated.
- [Research log](docs/RESEARCH_LOG.md): dated decisions and the history of the runs.
- [Measurement sheet](docs/MEASUREMENT_SHEET.md): the numbers to measure on the real bench before a sim-to-real comparison.
- [Plan](docs/PLAN.md): the current scope and what is left.

## Regenerate the media

To save the bench, wide, room, and top views to `artifacts/`:

```bash
.venv/bin/python scripts/render_scene.py
```

To record the demo again, with `ffmpeg` installed:

```bash
.venv/bin/python scripts/record_demo.py
ffmpeg -framerate 24 -i artifacts/demo_frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart docs/demo.mp4
ffmpeg -framerate 24 -i artifacts/demo_frames/frame_%04d.png -vf "fps=12,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer" docs/demo.gif
```

Both scripts need an OpenGL context. On a Linux machine with no display, set `MUJOCO_GL=egl`.

## Scene

- Arm: SO-101 follower from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100), Apache 2.0, stored under `models/so101`.
- Vial: 4 mL, 15 mm outer diameter, 45 mm capped height.
- Rack and holder: open wells. The drawn walls and floors collide.
- Bench: a light lab table with white cabinets, a backsplash, a vinyl floor, walls, a window, a shelf, and a hood. The contact surface is an invisible plane at the table top. Reagent bottles, a wash bottle, a flask, a tip box, a well plate, a tray, a pipette, a notebook, and the arm cable sit off the pick path. They are drawn only, and they do not collide.
- Grasp: the jaw meshes are drawn. Contact uses two pads of 4 mm radius on the jaws.

Code for the grasp, the scripted motion, the trial labels, the collision check, and the sweep is in `vial_bench/`. The scene file is `models/scene.xml`.

## License

The code in this repository is MIT. The SO-101 model files keep their Apache 2.0 license.
