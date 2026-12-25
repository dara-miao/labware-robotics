# Labware robotics

A robotics project for handling labware. The first scene is a MuJoCo simulation of an SO-101 arm: pick a capped vial out of a rack, carry it, and put it into a holder.

The simulation comes first. The same task is planned later on a real SO-101.

## What this scene is for

The arm has to finish with the vial sitting properly in the holder: down in the hole, upright, and still there after the gripper lets go. A failed place can be a missed grasp, a slip, a drop, a hit on the rim, a tilted vial, or a vial that slides out after release.

The later question is whether a failed place is real contact, or a mistake in the hidden collision shapes the simulator uses. Version 1 only builds the bench.

## What the role is, and what this is not

Warp’s robot-learning work is broader than this move. Their hiring pages describe chemistry tasks with labware, caps, liquids, powders, and instruments, plus learning from demonstrations and checking failures on real robots. This repo starts with one rigid-labware step, because that step can be scored honestly before liquids, a learned policy, or the real arm.

## Current status

The bench scene loads. A scripted SO-101 motion picks the capped vial from the rack and seats it in the holder. After release, the vial stays in the holder, upright.

```bash
.venv/bin/python scripts/run_pick.py
.venv/bin/python scripts/run_trials.py
```

`run_trials.py` repeats the place with small offsets and labels each attempt: seated, missed, slipped, dropped, rim, tilted, or unseated.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest
.venv/bin/python scripts/render_scene.py
```

`render_scene.py` needs an OpenGL context. If that is unavailable, the tests still check that the scene loads and the vial settles in the rack.

To open the viewer on macOS:

```bash
.venv/bin/mjpython scripts/view.py
```

## Model notes

- Arm: SO-101 follower model from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100), Apache 2.0, stored under `models/so101`.
- Vial: 4 mL, 15 mm outer diameter, 45 mm capped height.
- Rack and holder holes are built from a ring of boxes, so the hole stays open in the collision geometry.
- The jaw meshes are drawn, but the grasp contacts use two small pads. The raw jaw meshes slipped on the vial and dug into it.
- Numbers without a reliable source are listed in [docs/RESEARCH.md](docs/RESEARCH.md).

## License

The code in this repository is MIT. The SO-101 model files keep their Apache 2.0 license.
