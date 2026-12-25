# Research log

Decisions, experiments, and notes for the labware simulation. Measured sizes and their sources stay in [RESEARCH.md](RESEARCH.md).

## 2026-12-25

### Decisions

- The project is labware robotics. The first task is one rigid move: pick a capped 4 mL vial from a rack and seat it in a holder.
- Simulation comes first. The same vial, rack, holder, and SO-101 task can be repeated later on the real arm, and the failures compared.
- The arm stays the SO-101. A simpler arm is out. A more capable arm is only for a later task the SO-101 cannot do.
- Seated means the vial is in the holder hole, upright, and still there after the gripper opens and the arm moves away.
- A failed place is labeled by what happened: seated, missed, slipped, dropped, rim, tilted, or unseated.
- Version 1 is rigid labware only. Liquid, powder, pipetting, uncapping, and a trained policy are later.
- The research question is whether a failed seat is real contact or a simulator contact mistake, and which uncertain numbers decide whether the vial seats.
- The drawn rack and holder must be the shapes that collide. A picture of a solid tube, with the vial placed into a hidden hole, is not an acceptable model.
- The README is a project write-up: the question, the seating check, the labels, the current result, and how to run it.

### Experiments

- The SO-101 model from TheRobotStudio/SO-ARM100 loads after the mesh path is changed from `assets` to `so101/assets`.
- A rest keyframe without matching actuator targets lets the arm fall toward zero. The rest pose now sets `ctrl` from the keyframe.
- The first pick missed. The rest pose was a poor inverse-kinematics start, and selecting jaw-tip mesh vertices did not give a stable grasp point.
- The official jaw meshes slipped on the 15 mm vial and sank into it. Jaw mesh collision is off. The grasp uses two 4 mm sphere pads.
- Closing the hinged jaw moves the pad midpoint, so the open pose is shifted to compensate.
- A closed gripper command of 0.12 rad holds the vial. 0.11 rad was unreliable.
- The nominal scripted run seats the vial. After the holder was opened, the seated pose was about `[0.2199, -0.0547, 0.0030]`, upright, and the vial stayed after release.
- With the earlier holder, the default place-offset batch ended with 2 seated, 2 rim, 2 unseated, and 1 dropped.
- After the holder walls were rebuilt as an open cup, the same batch ended with 1 seated, 4 unseated, and 2 rim. Only the centered place seated.
- A vial dropped straight into the open holder settles on the floor, upright, and stays in the hole.
- After the vial settles in the rack, contact penetration against the rack floor is about 0.04 mm.
- Offscreen MuJoCo rendering on the machine used for this build failed until the OpenGL context stopped requiring an accelerated pixel format. The interactive viewer still cannot open there. Shadows on that renderer left broken patches on the bench, so shadows are off.

### Notes

- Holder hole radius 8.25 mm, rack well radius 8.5 mm, vial body diameter 15 mm, and cap diameter 16 mm are the current clearance numbers. The cap is close to the holder hole.
- Rack and holder friction, vial mass, pad size, and the closed gripper command are assumed. They are listed in [RESEARCH.md](RESEARCH.md).
- The next checks are contacts the arm could not have produced, a collision-shape check, and a sweep of the assumed numbers.
- A recording of the finished simulation belongs on the README after the simulation is accepted. It is not on the page yet.
