# Plan

## Scope now

Build the simulation first.

The project is labware robotics. The first scene is an SO-101 at a lab table. The task is to pick a capped vial from a rack and seat it in a holder. Seated means the vial is in the hole, upright, and still there after release.

## Later

Repeat the same task on a real SO-101: same vial, rack, and holder, then compare the real failures with the simulated ones.

## Milestones

1. Bench scene: arm, rack, capped vial, holder. Done.
2. Scripted pick and place. Success means the vial is seated and stays seated. Done for the nominal pose.
3. Trial harness with outcome labels. Done for a small batch of place offsets.
4. Guardrail for contacts the arm could not have produced. Done for the scripted pick.
5. Collision-geometry check on the vial, rack, and holder. Done for the current openings.
6. Sweep of assumed numbers: friction, grasp offset, place offset, closed gripper, vial diameter, and holder clearance. Done for the current scene.
7. README with the result. Updated with the labeled batch, the opening check, the sweep, the later experiments, and an index of the separate experiment write-ups.
8. Inspection toggles for contact trust, the success check, the failure stage, and the sim-to-real path. Done.
9. Contact tuning, label stability, pose noise, a lead-in holder, recovery, domain randomization, and system identification. Done for the current scene.
10. Contact guardrail for force, energy, and unstable steps. Matched repeats, a noise floor, a negative control, and a wall-shape check. Done for the current scene.
11. Experiment write-up. Each experiment has its own question, held settings, result, discussion, and limit. The README demo GIF opens the full video. Done.
12. Contact slide, 20 repeats, Gaussian insertion trials, contact randomization, grasp-close lift, and a held 2.5 mm search. Done for the current scene.

## Left for later

Liquid, powder, pipetting, uncapping, a trained policy, and the real SO-101 runs.
