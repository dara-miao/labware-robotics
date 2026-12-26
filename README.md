# Labware robotics

A MuJoCo simulation of an SO-101 arm picking up a capped lab vial and seating it in a holder, built to answer one question:

**When the vial does not end up seated, is that a real contact failure or an artifact of the simulator, and which uncertain numbers decide it?**

[![The SO-101 picks a capped 4 mL vial from the rack and seats it in the holder](docs/demo.webp)](docs/demo.mp4)

*The nominal pick, from above the rack to a seated vial. Click for the full video.*

**Status:** the simulation is done, and the next step is running the same pick on my real SO-101. All results below are from simulation. To try it, see [Run it yourself](#run-it-yourself).

## Main findings

So far, in simulation, it can be either. Small errors in the grasp or place are enough to lose the seat, but some failure labels change with the simulator's settings, and some seats rely on contacts too deep to trust.

1. **The nominal pick is clean and repeatable.** All 20 repeats seat with the same pose, force, and contact depth.
2. **The grasp is the weak point.** A 0.5 mm grasp offset slips, and a 0.1 mm nudge to the vial's starting position drops it. Of the six gripper closes tested, only the default 0.12 rad seats the vial.
3. **Small place errors matter.** With the grasp centered, a random 1 mm place error seats 49 of 60 trials. At 2 mm, that falls to 18 of 60.
4. **A seated vial is not proof of a good contact.** Adding a wider mouth to the holder raises the place batch from 1 seat to 4, but all four press deeper than the trust limit.
5. **Failure labels depend on how the walls are modeled.** Rebuilding the same hole from different collision shapes keeps the centered seat but changes one to three of the seven place labels.

## Why this project

A vial pick looks simple until the vial has to enter a hole only slightly wider than itself. A miss can start in the grasp, the carry, or the contact with the holder, and a single success flag does not say which. Even a success can hide a contact that no real arm could produce.

So this project scores the move before adding liquids, a learned policy, or hardware. The simulated labels are the baseline for the real SO-101 runs that come next.

## The setup

![The lab bench from the room, wide, bench, and top cameras](docs/scene.webp)

- **Arm:** an SO-101 follower from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100). The official jaw meshes slipped on the vial and sank into it, so they are drawn only. Two sphere pads of 4 mm radius do the gripping.
- **Vial:** 4 mL, 15 mm in diameter and 45 mm tall with its cap, from the Chemglass and Wheaton listings.
- **Rack and holder:** open wells with radii of 8.5 mm and 8.25 mm. Both sizes are assumed.
- **Motion:** move above the rack, lower, close, lift, carry, lower, open, and retreat.

Every scene number is marked sourced, borrowed, or assumed in the [research notes](docs/RESEARCH.md).

### What you see is what collides

Physics engines do not collide the detailed meshes they draw, so a picture can hide a contact error. In an early version, a solid visual cylinder covered the holder's hole. Now the drawn rack and holder walls are the same shapes the solver uses. MuJoCo collides convex shapes, so each round wall is built from boxes: 16 for the holder and 12 for the rack.

The bench contact is an invisible plane at the table top. The bottles, tip box, and other props are drawn only and sit off the pick path.

## How an attempt is scored

A vial counts as **seated** only when, after the gripper opens and the arm moves away, it is in the hole, upright, and still there. In the hole means within 4 mm of center and between 1 mm and 10 mm high. Upright means within about 18 degrees of vertical. Every other outcome gets a label that says what went wrong:

| Label | Meaning |
| --- | --- |
| missed | The gripper never touched the vial |
| slipped | The gripper touched the vial, and the vial was not lifted |
| dropped | The vial was lifted, then lost before the place finished |
| rim | The vial ended near the holder, and it is not seated |
| tilted | The vial is not upright after release |
| unseated | The place failed in another way |

A separate **guardrail** checks whether the contact can be trusted. It flags:

- penetration deeper than 1.5 mm
- a peak force on the vial above 20 N
- an energy gain above 0.05 J/kg after release
- contact between the vial and any part of the arm except the pads
- a vial below the bench, or an unstable simulation step

The nominal pick raises no flags: its deepest contact is 0.87 mm and its peak force is 0.88 N. All of these cutoffs are project rules, not MuJoCo limits.

![The inspector playing the pick and reporting the seated result](docs/inspector.webp)

*The inspector shows the contact, seat check, and failure label as the pick runs.*

## Results

Shifting only the place target shows how the seat is lost:

| Place offset | Result |
| --- | --- |
| none | seated |
| +3 mm in x | tilted |
| −3 mm in x | tilted |
| +3 mm in y | rim |
| −3 mm in y | tilted |
| +6 mm in x | rim |
| +6 mm in y | rim |

The three tilted vials also sink 5.20 mm to 6.00 mm into the bench as they fall, so the guardrail does not trust those contacts. A smaller timestep and a stiffer bench do not bring that depth under the limit. This is still an open problem.

The simulator has limits of its own. In a separate cube test, MuJoCo's default friction cone turns a 15° slide by 11.52°, while the elliptic cone stays within 0.13°. On the vial pick, though, switching to the elliptic cone tips the centered vial.

### All 24 experiments

Each experiment changes one setting and reruns the same pick, except where several numbers are randomized together. The [experiment write-ups](docs/EXPERIMENTS.md) give the question, method, result, and limit of each one.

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
| 15. Domain randomization | Mass, friction, damping, delay, pose, camera, and light | One of eight episodes seats. |
| 16. System identification | Replay a lift and a drop | Lift height does not pick one vial friction. The drop matches a 0.02 s contact. |
| 17. Privileged and sensor views | Exact pose versus a noisy pose | On the nominal seat, the two seat checks agree. |
| 18. Sim to real | Real SO-101 attempts | Waiting for real runs. |
| 19. Cube slide and drag | Heading, friction cone, and timestep | A 15° pyramidal slide finishes 11.52° off. The elliptic cone keeps the slides within 0.13°. |
| 20. Twenty centered repeats | The same centered pick, 20 times | All 20 seat. Pose, force, and depth stay the same. |
| 21. Gaussian place error | Place target shifted by σ = 1 mm or 2 mm, 60 trials | 49 of 60 seat at 1 mm, and 39 of those seats stay inside the guardrail. 18 of 60 seat at 2 mm, and 13 of those seats stay inside the guardrail. |
| 22. Contact randomization | Stiffness and friction drawn over 30 insertions | 14 of 30 seat at 1 mm place error. Seven of those seats stay inside the guardrail. |
| 23. Grasp close and lift | Closed gripper from 0.14 rad to 0.10 rad | Only 0.12 rad seats. |
| 24. Held search | 2.5 mm search after a missed place | The search seats the +2 mm x place and the +3 mm y rim. Both seats press more than 1.5 mm. |

Four published studies shaped the later checks: contact solver tests ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)), repeated runs ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)), insertion under Gaussian error ([Van Wyk et al., 2018](https://doi.org/10.1109/TRO.2018.2791591)), and search before release ([Butterworth et al., 2023](https://arxiv.org/abs/2307.00671)).

## Reproducibility

Contact results depend on the MuJoCo version, so this project pins 4.2.0. In the releases tested from 3.3.7 to 4.2.0, the place labels vary, and the centered pick itself fails on 3.3.7 through 3.7.0, 3.11.0, and 3.12.0.

This README reports the original record. A clean install on Linux x86-64 with MuJoCo 4.2.0 reproduces the main findings, but not every count:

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
| Place labels changed by wall shape | 1 to 3 of 7 | 1 to 4 of 7 |
| 15° cube slide, pyramidal cone | 11.52° off | 11.52° off |

Treat the exact counts and depths as approximate, and any single failure label with caution.

## Limitations

- **No real-arm data yet.** The real SO-101 may behave differently under the same commands.
- **Assumed inputs.** The holder, rack, pads, and several friction and mass values have not been measured.
- **Small samples.** Most settings were run once, and each randomized insertion set used one seed.
- **Narrow scope.** Liquids, powders, pipetting, uncapping, and trained policies are not covered.

## Next step: the real SO-101

I have the arm, so the next step is to repeat this pick on it:

1. Measure the real vial, rack, holder, and grip, and replace the assumed numbers using the [measurement sheet](docs/MEASUREMENT_SHEET.md).
2. Run the same scripted pick, and score each attempt with the same three-part seat check.
3. Compare the real labels with the simulated ones, to see which failures are real and which come from the simulator.

## Run it yourself

You need Python 3.11 or newer.

```bash
git clone https://github.com/dara-miao/labware-robotics.git
cd labware-robotics
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python scripts/run_pick.py
```

The last command runs the nominal pick and prints `seated: True`.

To watch it, start the inspector and open [http://127.0.0.1:8765](http://127.0.0.1:8765) on the same computer:

```bash
.venv/bin/python scripts/inspect_app.py
```

If port 8765 is already in use, pick another one and open that address instead:

```bash
INSPECT_PORT=8766 .venv/bin/python scripts/inspect_app.py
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

To save still images of the scene to `artifacts/`, run `scripts/render_scene.py`. To record the demo again, with `ffmpeg` installed:

```bash
.venv/bin/python scripts/record_demo.py
ffmpeg -framerate 24 -i artifacts/demo_frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart docs/demo.mp4
ffmpeg -i docs/demo.mp4 -vf "fps=12,scale=640:-1:flags=lanczos" -c:v libwebp_anim -quality 70 -compression_level 6 -loop 0 docs/demo.webp
```

Rendering needs an OpenGL context. On a Linux machine with no display, set `MUJOCO_GL=egl`.

## More

- [Experiments](docs/EXPERIMENTS.md): the full write-up of every run
- [Research notes](docs/RESEARCH.md): the source and status of every number
- [Research log](docs/RESEARCH_LOG.md): the full record of decisions, runs, and fixes
- [Measurement sheet](docs/MEASUREMENT_SHEET.md): what to measure on the real bench
- [Plan](docs/PLAN.md): current scope and next steps

The simulation code is in `vial_bench/`, and the scene is `models/scene.xml`.

## License

The code is MIT. The SO-101 model files in `models/so101` keep their Apache 2.0 license.
