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
- The bench picture can look like a lab table. The rack and holder holes stay open, and the drawn collision shapes stay the ones that collide. Side props are visual only, so they do not change the pick.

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
- The carry check was recorded after the vial had already been lowered into the holder. A seated vial is then below the carry height, so a successful place could be marked as not held. The carry is now checked at the end of the carry, before the place lowers the vial.
- A tipped vial that left the holder was labeled unseated, because the tilted label required the vial to stay over the holder. A vial that is not upright after release is now labeled tilted.
- After that label change, the default place-offset batch ends with 1 seated, 3 tilted, and 3 rim.
- The same batch, with the contact guardrail on each attempt: the centered seat and both 6 mm rim results stay within 0.87 mm of penetration. The three tilted results reach 5.20 mm, 6.00 mm, and 5.54 mm between the bench and the vial. The +3 mm y rim reaches 1.57 mm between a pad and the vial.
- Making only the bench contact stiffer reduces that impact depth and leaves the default batch labels unchanged. With bench `solref` time constant 0.004, the three tilted results reach 3.71 mm, 2.84 mm, and 2.79 mm. The penetration is smaller, and it is still deeper than 1.5 mm. The scene keeps the default contact.
- Stiffening the vial contact does not keep the nominal seat. Vial `solref` 0.01 with a stiffer bench, and vial `solref` 0.008 or 0.004 alone, all change the centered place away from seated. A smaller timestep with the stiffer bench still leaves the tilted results near 3.9 mm.
- A vial dropped straight into the open holder settles on the floor, upright, and stays in the hole.
- After the vial settles in the rack, contact penetration against the rack floor is about 0.04 mm.
- Offscreen MuJoCo rendering on the machine used for this build failed until the OpenGL context stopped requiring an accelerated pixel format. The interactive viewer still cannot open there. Shadows on that renderer left broken patches on the bench, so shadows are off.
- The bench scene now has a finite table, legs, a tiled floor, walls, and a window. The contact surface is still the invisible plane at the table top. After that change, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.
- The bench texture was too faint, so the table read as flat gray. The bench is now a darker epoxy surface. The table, backsplash, outlet, arm cable, and extra side props are drawn only. A visual rack block left a gap around the real well, so that block was removed. The rack and holder holes stay the colliding shapes. After the darker bench, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.
- The bench is now a light lab room: a pale table, white cabinets, a shelf, a hood, and brighter walls. Reagent bottles, a wash bottle, a flask, an open tip box, and a well plate sit off the pick path and do not collide. The rack and holder holes stay open. After that change, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.

### Notes

- Holder hole radius 8.25 mm, rack well radius 8.5 mm, vial body diameter 15 mm, and cap diameter 16 mm are the current clearance numbers. The seated cap stays above the holder wall.
- Rack and holder friction, vial mass, pad size, and the closed gripper command are assumed. They are listed in [RESEARCH.md](RESEARCH.md).
- The README now shows the nominal pick. The vial starts in the rack and ends seated in the holder.
- The viewer and the browser inspector can show contact trust, the three-part success check, the failure stage, and the sim-to-real path.
- The first experiment pass printed every label from one script. Each experiment was then run on its own, with the question, the held settings, the result, and the reading written in the separate-run notes below.
- The browser inspector now shows those four panels as readable cards, with the contact depth, the seat checks, the stage, and the sim-to-real status.
- The inspector action is start pick-and-place. The scene plays that motion, and the page has light mode and dark mode.
- The inspector page uses a warm gray field, charcoal type, hairline rules, and an orange primary action. Panel labels are small mono type. The theme control is a sun or moon mark in the top right.
- The inspector uses one sans family. The four panels stay visible. The run control is a play and pause mark. Funnel nest, pose error from 0 mm to 5 mm, and Randomize are separate from the run. Idle label and sim-to-real fields show marked sample values until a run or a real log fills them.
- Play rewinds the scene to the rack pose, then starts the motion. The inspector publishes frames from a background render, so the pick-and-place playback updates faster than the earlier one-frame-at-a-time refresh.
- The inspector heading now says that play runs the pick, and that the arm picks up the capped vial, carries it, and seats it. The panels check the seat, the failed check, and the stage that broke.
- The inspector numbers are listed in [RESEARCH.md](RESEARCH.md). Contact depth is a MuJoCo penetration reading. The 1.5 mm trust limit, the 4 mm hole window, and the 0.95 upright score are assumed project rules. Idle label and sim-to-real values marked sample are placeholders. The vial capacity, 15 mm diameter, and 45 mm capped height are sourced from Chemglass and Wheaton listings.
- The experiment write-up is in [EXPERIMENTS.md](EXPERIMENTS.md) and in the README. The current scene was run again, and the nominal seat, the solver table, the seven place-offset labels, the pose-noise labels, the lead-in batch, the recovery labels, and the eight randomized episodes matched the earlier notes. Contact-model papers support checking the timestep and the solver. The real-arm comparison is still open.
- The contact guardrail now also flags a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, and an unstable step. On the current place batch, peak vial force stayed between 0.88 N and 2.88 N, and the energy gain stayed at or below 0.00055 J/kg. The untrustworthy labels on that batch are still the deep penetrations.
- The seven place-offset labels stayed the same on a repeat, on a 0.001 mm start nudge, and after recoloring a drawn bottle that does not collide. A 0.1 mm start nudge dropped every attempt.
- Rebuilding the walls as 32 boxes, 24 capsules, or 24 sphere rings kept the centered seat and changed one to three failed-place labels. The scene keeps the current boxes.
- A smaller timestep left the +3 mm x tilt about 6.4 mm into the bench. A stiffer bench contact reduced that depth and left it above 1.5 mm.
- The centered seat stays seated at timesteps 0.002, 0.001, and 0.0005, and with more solver iterations. Stiff contact and soft contact drop the vial during the carry and penetrate more than 1.5 mm. An elliptic cone tips the vial with a 0.90 mm contact. Extra no-slip iterations tip the vial and reach 4.90 mm.
- The seven place-offset labels stay the same across those timestep and iteration changes.
- Pose noise of 1 mm, 2 mm, and 3 mm slips on the lift. At 5 mm, two seeds slip and one misses the grasp.
- A 10.5 mm lead-in above the open 8.25 mm holder changes the place batch from 1 seated, 3 tilted, and 3 rim to 4 seated and 3 tilted. The lower hole and the lead-in mouth stay open. Those four seats all press more than 1.5 mm into the holder floor or a pad.
- One recovery seats the +3 mm y rim and the +6 mm x rim. Both recovered seats press more than 1.5 mm into the holder floor. The +3 mm x tilt drops during the retry.
- Eight domain-randomized episodes seat one vial, drop four, and tip three.
- Vial friction from 0.3 to 0.75 matches the recorded lift height. Friction 0.9 does not. A drop into the holder identifies the contact time constant as 0.02 s. The real SO-101 comparison is waiting for measured runs.

### Separate runs

The first pass printed every label from one script. These runs were repeated one experiment at a time. Each one has the question, what stayed fixed, what changed, the result, and the reading.

#### Nominal pick

- Question: does the centered pick still seat, and is that contact trustworthy?
- Held fixed: the default scene, the default solver, and the centered grasp and place.
- Result: seated, stage done. The three seat checks all passed. The deepest contact was 0.87 mm between the rack floor and the vial body. No guardrail flag.
- Reading: the baseline seat is a clean contact. Later failures are compared with this run.

#### Contact and solver tuning

- Question: does the centered seat stay seated when one contact or solver setting changes, and is the contact still trustworthy?
- Held fixed: the centered pick. One setting changed in each run.
- Result: the default, 1 ms, 0.5 ms, and 200 solver iterations all seated, with deepest contact from 0.87 mm to 1.02 mm, all on the rack floor. Stiff contact dropped the vial during the carry and reached 2.66 mm on the bench. Soft contact dropped the vial and reached 11.95 mm on the bench. The elliptic cone tipped the vial at the place, and the deepest contact stayed 0.90 mm on the rack floor. No-slip iterations tipped the vial and reached 4.90 mm on the bench.
- Reading: a smaller timestep and more iterations do not change this seat. A stiff or soft contact loses the vial in the carry, and that contact is not trustworthy. The elliptic cone changes the place with a shallow contact, so that tilt can be a real contact result. The no-slip tilt includes a deep bench contact, so that label is not a clean miss.
- Limit: each setting was checked on the centered pick only.

#### Label stability

- Question: do the seven place-offset labels stay the same when the timestep or the solver iteration count changes?
- Held fixed: the default place offsets of 0, 3 mm, and 6 mm.
- Result: all seven labels stayed the same at the default timestep, 1 ms, 0.5 ms, and 200 iterations: seated, tilted, tilted, rim, tilted, rim, rim.
- Follow-up: the earlier 1 mm place offset in x was checked on its own, because that case had changed with the timestep before. At the default timestep it tilted, and the vial reached 5.09 mm into the bench. At 0.5 ms it seated, with 1.19 mm on the holder floor.
- Reading: the 3 mm and 6 mm labels are stable across these settings. The 1 mm x tilt is not stable, and the default-timestep tilt includes a deep bench contact. That one failure is still a simulator result.

#### Pose noise

- Question: how much error in the grasp and place targets can the scripted motion tolerate?
- Held fixed: the default scene. The rack target and the holder target were each shifted by a seeded random amount.
- Result: 0 mm seated on all three seeds. At 1 mm, 2 mm, and 3 mm, every seed slipped on the lift, and each of those runs had contact deeper than 1.5 mm. At 5 mm, two seeds slipped and one missed the grasp.
- Follow-up: seed 1 was split into grasp noise only and place noise only. At 1 mm, the grasp draw was about 0.02 mm in x and 0.90 mm in y, and the vial dropped during the carry. The place draw of about 0.71 mm in x and 0.90 mm in y still seated. At 2 mm, grasp noise slipped on the lift, and place noise still seated.
- Reading: the first stage that breaks is the grasp. A place error of about 1 mm, on its own, did not lose this seat. The slipped runs also sank more than 1.5 mm, so those labels are not clean contact results either.

#### Lead-in holder

- Question: does a wider open mouth make the place easier, and do those seats stay trustworthy?
- Held fixed: the lower hole stayed 8.25 mm. An open upper ring of 10.5 mm inside radius was added. The mouth and the lower hole were measured and both stayed empty.
- Result: the place batch changed from 1 seated, 3 tilted, and 3 rim to 4 seated and 3 tilted. The centered place, the −3 mm x place, and both 3 mm y places seated. The +3 mm x place and both 6 mm places tipped.
- Contact follow-up: none of the four seated lead-in runs was trustworthy. The centered seat reached 2.20 mm on the holder floor. The −3 mm x seat reached 2.87 mm on the holder floor. The +3 mm y seat reached 2.54 mm between a pad and the vial. The −3 mm y seat reached 2.16 mm on the holder floor. The +3 mm x tilt stayed within 0.87 mm.
- Reading: the lead-in changes several labels from rim or tilt to seated. Those new seats still press more than 1.5 mm into the holder floor or the pad. A better label count is not yet a trustworthy seat.

#### Recovery

- Question: after a failed place, can one regrasp and a centered seat recover the vial?
- Held fixed: the default holder. The first place used a 3 mm or 6 mm offset. The retry used the vial pose after that failure.
- Result: the +3 mm x tilt dropped on the retry. The +3 mm y rim and the +6 mm x rim both seated on the retry.
- Contact follow-up: both recovered seats reached more than 1.5 mm on the holder floor, 3.05 mm and 2.64 mm. The first +6 mm x rim itself had been trustworthy, at 0.87 mm.
- Reading: the retry can put a rim vial into the hole. The recovered seat is not yet a clean contact. A vial that has already tipped is not recovered by this motion.

#### Domain randomization

- Question: does the scripted pick stay seated when mass, friction, damping, delay, pose, camera, and light are drawn together?
- Held fixed: eight episodes, seed 7, with the ranges already used by the randomization tool.
- Result: episode 0 seated and stayed trustworthy. Episodes 1, 2, 4, and 5 dropped the vial during the carry. Episodes 3, 6, and 7 tipped at the place. Only episode 0 had no contact flag.
- Follow-up: delay and rack shift were changed one at a time, with the controller given the rack pose. A 4 ms delay tipped the vial. Delays of 8 ms and 12 ms still seated. Rack shifts of 1 mm and 2 mm still seated.
- Reading: the combined draw usually loses the seat. Delay alone does not explain that, because a longer delay still seated. A 2 mm rack shift alone also still seated. The combined failure is not yet assigned to one number.

#### System identification

- Question: can a recorded motion recover a contact number?
- Held fixed: the default scene. The lift height was recorded, then replayed at five vial frictions. A separate drop into the holder was replayed at three contact time constants.
- Result: friction 0.3, 0.45, 0.6, and 0.75 all matched the lift height exactly. Friction 0.9 changed the height by 1.22 mm on average, and the pick still seated. The drop matched the scene time constant of 0.02 s. Time constants of 0.008 s and 0.04 s both left a height error.
- Reading: the lift recording does not identify one vial friction. The drop recording does identify the contact time constant.

#### Privileged signals and sensor signals

- Question: after a seated pick, do the privileged view and the sensor view give the same seat check?
- Held fixed: the nominal pick. The privileged view used the exact pose and the contact force. The sensor view used joint positions and a vial pose with no added noise, then with 3 mm of noise.
- Result: after the seat, both views scored the vial as seated. With 3 mm of sensor noise, this one draw still agreed.
- Reading: the two views can share the seat check. One noisy draw is not a noise study. The seat window is 4 mm, so a 3 mm pose error can still fall inside it.

#### Sim to real

- Question: can a real SO-101 attempt be scored with the same seat check?
- Result: the comparison is waiting for real runs. The simulated place batch is seated, tilted, tilted, rim, tilted, rim, rim. The real log still needs the label, the stage, the success checks, the vial position, the upright score, and the release.
- Reading: the path is ready on the simulation side. No real attempt has been compared yet.

### Collision check and contact guardrail

- Holder opening, measured through the wall at mid-height: 8.25 mm to 8.42 mm. Body clearance is 0.75 mm. The hole is empty, and the wall is closed at radii 9 mm, 11 mm, and 13 mm.
- Rack opening: 8.51 mm to 8.81 mm. Body clearance is 1.01 mm. The well is empty, and the wall is closed at the same radii.
- When the vial is seated, its bottom is about 3 mm above the bench and its top is about 48 mm above the bench. The holder wall ends at 25 mm, so the cap stays above the holder. Cap clearance does not decide this seat.
- Nominal pick: the vial seats, the deepest contact is 0.87 mm between the rack floor and the vial body, and the vial does not touch any arm geom except the two pads. The guardrail flags penetration deeper than 1.5 mm, contact with another arm geom, or a vial below the bench. The nominal pick has none of those flags.

### Assumed-number sweep

Each row is one scripted pick. Penetration is the deepest contact during that run.

| Change | Result | Deepest contact |
| --- | --- | --- |
| none | seated | 0.87 mm, rack floor and vial body |
| grasp offset 0.5 mm in x | slipped | 2.15 mm, vial body and rack wall |
| grasp offset 1 mm in x | slipped | 4.18 mm, bench and vial body |
| grasp offset 1 mm in y | slipped | 2.43 mm, vial body and rack wall |
| grasp offset 2 mm in x | slipped | 1.50 mm, rack floor and vial body |
| grasp offset 2 mm in y | slipped | 4.36 mm, bench and vial body |
| place offset 1 mm in x | tilted | 5.09 mm, bench and vial body |
| place offset 1 mm in y | seated | 0.87 mm, rack floor and vial body |
| place offset 2 mm in x | seated | 3.20 mm, holder floor and vial body |
| place offset 3 mm in x | tilted | 5.20 mm, bench and vial body |
| vial friction 0.3 | seated | 0.87 mm, rack floor and vial body |
| vial friction 0.6 | seated | 0.87 mm, rack floor and vial body |
| vial friction 0.9 | seated | 3.28 mm, holder floor and vial body |
| closed gripper 0.12 rad | seated | 0.87 mm, rack floor and vial body |
| closed gripper 0.115 rad | dropped | 5.47 mm, bench and vial body |
| closed gripper 0.11 rad | slipped | 2.90 mm, vial body and rack wall |
| holder hole 7.60 mm | tilted | 5.33 mm |
| holder hole 7.80 mm | seated | 1.47 mm |
| holder hole 8.00 mm | seated | 1.28 mm |
| holder hole 8.25 mm | seated | 0.87 mm |
| holder hole 8.50 mm | seated | 0.87 mm |
| holder hole 9.00 mm | seated | 0.87 mm |
| vial diameter 14.0 mm | slipped | 2.24 mm |
| vial diameter 14.5 mm | seated | 0.87 mm |
| vial diameter 15.0 mm | seated | 0.87 mm |
| vial diameter 15.5 mm | dropped | 6.78 mm |
| vial diameter 16.0 mm | dropped | 3.68 mm |

- The grasp is narrow. At the closed command of 0.12 rad, each pad presses the vial with about 0.12 N to 0.15 N. During the lift the vial slides up in the pads, and the pads finish on the cap. A grasp offset of 0.5 mm already slips or drops the vial.
- Closing tighter does not fix that. With the pose compensated for the tighter close, 0.115 rad drops the vial during the carry, and 0.11 rad slips on the lift.
- Place results are not ordered by offset size. At the default timestep, a 1 mm place offset in y seats, a 1 mm offset in x tips the vial, and a 2 mm offset in x seats after the vial leaves the pads and falls into the holder.
- A seated label can still include a bad contact. The 2 mm place offset and the 0.9 vial friction both seat, and both reach about 3.2 mm of penetration on the holder floor.
- A tipped vial that lands on the bench can sink several millimetres into the bench during the impact, then settle near the lying height of 7.5 mm. A vial dropped on its side shows the same kind of impact penetration, about 3.4 mm, and then settles at about 7.4 mm.
- The default place batch, with offsets of 3 mm and 6 mm, kept the same labels at timesteps 0.002, 0.001, and 0.0005: 1 seated, 3 tilted, and 3 rim. The 1 mm place offset in x tipped at 0.002 and seated at 0.0005. That one outcome depends on the timestep.
- Solver settings also change the outcome. No-slip iterations kept a 1 mm grasp offset from slipping, and the nominal place then ended on the rim. An elliptic friction cone and a higher friction impedance both changed the nominal seat into a tilt.

### Notes after the checks

- The numbers that decided the nominal seat in this sweep are the grasp offset, the place offset, the closed gripper command, the vial diameter, and the holder hole.
- Vial friction from 0.3 to 0.9 still seated.
- With the 15 mm vial, a holder hole of 7.60 mm tips the vial. Holes from 7.80 mm to 9.00 mm still seat the centered place. The wall was rebuilt for each hole and stayed closed.
- Vial diameter changes the grasp. At 14.0 mm the pads touch the vial and the lift slips. At 14.5 mm and 15.0 mm the vial seats. At 15.5 mm and 16.0 mm the vial lifts, then drops during the carry.
- A failed seat is not automatically a real miss. Several failed runs, and two seated runs, include contact deeper than 1.5 mm.
