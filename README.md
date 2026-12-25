# Labware robotics

An SO-101 arm in MuJoCo picks a capped 4 mL vial out of a rack, carries it, and seats it in a holder.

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
| tilted | The vial is near the holder and not upright |
| unseated | The place failed in another way |

The drawn rack and holder are the shapes that collide. Each hole is open, so the vial has to enter through that opening. Sizes and friction values are marked sourced, borrowed, or assumed in [docs/RESEARCH.md](docs/RESEARCH.md). Decisions, experiments, and notes are in [docs/RESEARCH_LOG.md](docs/RESEARCH_LOG.md).

The same pick and place is planned later on a real SO-101, with the same vial, rack, and holder. The simulated labels are the comparison for those real attempts.

## Current result

A scripted motion seats the vial when the place target is the holder centre. After release, the vial stays in the holder, upright.

The same motion is then repeated with the place target shifted by a few millimetres.

| Place offset | Result |
| --- | --- |
| none | seated |
| +3 mm in x | unseated |
| −3 mm in x | unseated |
| +3 mm in y | unseated |
| −3 mm in y | unseated |
| +6 mm in x | rim |
| +6 mm in y | rim |

That batch ends with 1 seated, 4 unseated, and 2 rim. The centered place works. A few millimetres of place error does not.

## What comes next

- Check for contacts the arm could not have produced.
- Check the collision shapes of the vial, rack, and holder against the drawn scene.
- Vary the assumed numbers: friction, grasp offset, vial diameter, and holder clearance.
- Repeat the same task on a real SO-101 and compare the failures.

Liquid, powder, pipetting, uncapping, and a trained policy are outside the current work.

## Run it

Python 3.10 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python scripts/run_pick.py
.venv/bin/python scripts/run_trials.py
```

`run_pick.py` prints the nominal place. `run_trials.py` prints one line per offset and the label counts.

To save a picture of the scene:

```bash
.venv/bin/python scripts/render_scene.py
```

That script needs an OpenGL context. If the picture cannot be saved, the tests still check that the scene loads and the vial settles in the rack.

To open the viewer on macOS:

```bash
.venv/bin/mjpython scripts/view.py
```

## Scene

- Arm: SO-101 follower from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100), Apache 2.0, stored under `models/so101`.
- Vial: 4 mL, 15 mm outer diameter, 45 mm capped height.
- Rack and holder: open wells. The drawn walls and floors collide.
- Bench: a lab table against a plain wall. The contact surface is the table top.
- Grasp: the jaw meshes are drawn. Contact uses two small pads on the jaws. The raw jaw meshes slipped on the vial and sank into it.

Code for the grasp, the scripted motion, and the trial labels is in `vial_bench/`. The scene file is `models/scene.xml`.

## License

The code in this repository is MIT. The SO-101 model files keep their Apache 2.0 license.
