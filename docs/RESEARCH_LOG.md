# Research log

Decisions, experiments, and notes for the labware simulation. Measured sizes and their sources stay in [RESEARCH.md](RESEARCH.md).

This is the full record. The entries for 2026-12-25 keep their original wording, grouped by topic. Where a later entry changes an earlier one, the later entry is current.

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
- The README is a project write-up: the question, the seating check, the labels, the current result, and how to run it. The demo GIF opens the full video. Each experiment is written on its own in [EXPERIMENTS.md](EXPERIMENTS.md).
- The bench picture can look like a lab table. The rack and holder holes stay open, and the drawn collision shapes stay the ones that collide. Side props are visual only, so they do not change the pick.

### Building the pick

- The SO-101 model from TheRobotStudio/SO-ARM100 loads after the mesh path is changed from `assets` to `so101/assets`.
- A rest keyframe without matching actuator targets lets the arm fall toward zero. The rest pose now sets `ctrl` from the keyframe.
- The first pick missed. The rest pose was a poor inverse-kinematics start, and selecting jaw-tip mesh vertices did not give a stable grasp point.
- The official jaw meshes slipped on the 15 mm vial and sank into it. Jaw mesh collision is off. The grasp uses two 4 mm sphere pads.
- Closing the hinged jaw moves the pad midpoint, so the open pose is shifted to compensate.
- A closed gripper command of 0.12 rad holds the vial. 0.11 rad was unreliable.
- The nominal scripted run seats the vial. After the holder was opened, the seated pose was about `[0.2199, -0.0547, 0.0030]`, upright, and the vial stayed after release.

### Holder, carry check, and labels

- With the earlier holder, the default place-offset batch ended with 2 seated, 2 rim, 2 unseated, and 1 dropped.
- After the holder walls were rebuilt as an open cup, the same batch ended with 1 seated, 4 unseated, and 2 rim. Only the centered place seated.
- The carry check was recorded after the vial had already been lowered into the holder. A seated vial is then below the carry height, so a successful place could be marked as not held. The carry is now checked at the end of the carry, before the place lowers the vial.
- A tipped vial that left the holder was labeled unseated, because the tilted label required the vial to stay over the holder. A vial that is not upright after release is now labeled tilted.
- After that label change, the default place-offset batch ends with 1 seated, 3 tilted, and 3 rim.
- The same batch, with the contact guardrail on each attempt: the centered seat and both 6 mm rim results stay within 0.87 mm of penetration. The three tilted results reach 5.20 mm, 6.00 mm, and 5.54 mm between the bench and the vial. The +3 mm y rim reaches 1.57 mm between a pad and the vial.

### Contact stiffness and settling

- Making only the bench contact stiffer reduces that impact depth and leaves the default batch labels unchanged. With bench `solref` time constant 0.004, the three tilted results reach 3.71 mm, 2.84 mm, and 2.79 mm. The penetration is smaller, and it is still deeper than 1.5 mm. The scene keeps the default contact.
- Stiffening the vial contact does not keep the nominal seat. Vial `solref` 0.01 with a stiffer bench, and vial `solref` 0.008 or 0.004 alone, all change the centered place away from seated. A smaller timestep with the stiffer bench still leaves the tilted results near 3.9 mm.
- A vial dropped straight into the open holder settles on the floor, upright, and stays in the hole.
- After the vial settles in the rack, contact penetration against the rack floor is about 0.05 mm.

### Scene and rendering

- Offscreen MuJoCo rendering on the machine used for this build failed until the OpenGL context stopped requiring an accelerated pixel format. The interactive viewer still cannot open there. Shadows on that renderer left broken patches on the bench, so shadows are off.
- The bench scene now has a finite table, legs, a tiled floor, walls, and a window. The contact surface is still the invisible plane at the table top. After that change, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.
- The bench texture was too faint, so the table read as flat gray. The bench is now a darker epoxy surface. The table, backsplash, outlet, arm cable, and extra side props are drawn only. A visual rack block left a gap around the real well, so that block was removed. The rack and holder holes stay the colliding shapes. After the darker bench, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.
- The bench is now a light lab room: a pale table, white cabinets, a shelf, a hood, and brighter walls. Reagent bottles, a wash bottle, a flask, an open tip box, and a well plate sit off the pick path and do not collide. The rack and holder holes stay open. After that change, the nominal pick still seated the vial at about `[0.2199, -0.0547, 0.0030]`.

### Notes on sizes and sources

- Holder hole radius 8.25 mm, rack well radius 8.5 mm, vial body diameter 15 mm, and cap diameter 16 mm are the current clearance numbers. The seated cap stays above the holder wall.
- Rack and holder friction, vial mass, pad size, and the closed gripper command are assumed. They are listed in [RESEARCH.md](RESEARCH.md).

### README, viewer, and inspector

- The README now shows the nominal pick. The vial starts in the rack and ends seated in the holder. The GIF is a link to the full video.
- The viewer and the browser inspector can show contact trust, the three-part success check, the failure stage, and the sim-to-real path.
- The first experiment pass printed every label from one script. Each experiment was then run on its own. The write-up of each experiment is in [EXPERIMENTS.md](EXPERIMENTS.md).
- The browser inspector now shows those four panels as readable cards, with the contact depth, the seat checks, the stage, and the sim-to-real status.
- The inspector action is start pick-and-place. The scene plays that motion, and the page has light mode and dark mode.
- The inspector page uses a warm gray field, charcoal type, hairline rules, and an orange primary action. Panel labels are small mono type. The theme control is a sun or moon mark in the top right.
- The inspector uses one sans family. The four panels stay visible. The run control is a play and pause mark. Funnel nest, pose error from 0 mm to 5 mm, and Randomize are separate from the run. Idle label and sim-to-real fields show marked sample values until a run or a real log fills them.
- Play rewinds the scene to the rack pose, then starts the motion. The inspector publishes frames from a background render, so the pick-and-place playback updates faster than the earlier one-frame-at-a-time refresh.
- The inspector heading now says that play runs the pick, and that the arm picks up the capped vial, carries it, and seats it. The panels check the seat, the failed check, and the stage that broke.
- The inspector numbers are listed in [RESEARCH.md](RESEARCH.md). Contact depth is a MuJoCo penetration reading. The 1.5 mm trust limit, the 4 mm hole window, and the 0.95 upright score are assumed project rules. Idle label and sim-to-real values marked sample are placeholders. The vial capacity, 15 mm diameter, and 45 mm capped height are sourced from Chemglass and Wheaton listings.

### Write-ups and guardrail

- The experiment write-up is in [EXPERIMENTS.md](EXPERIMENTS.md) and in the README. The current scene was run again, and the nominal seat, the solver table, the seven place-offset labels, the pose-noise labels, the lead-in batch, the recovery labels, and the eight randomized episodes matched the earlier notes. Contact-model papers support checking the timestep and the solver. The real-arm comparison is still open.
- Each experiment is now written on its own: the question, what stayed fixed, what changed, the result, the discussion, and the limit. The README indexes those experiments and keeps the current result.
- The contact guardrail now also flags a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, and an unstable step. On the current place batch, peak vial force stayed between 0.880 N and 2.878 N, and the energy gain stayed at or below 0.000554 J/kg. The untrustworthy labels on that batch are still the deep penetrations.

### Experiment results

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
- A cube slide on the default pyramidal cone turns a 15° heading by 11.52°. The elliptic cone keeps those slides within 0.13°. A 2 ms cube drag ends 10 mm farther than a 0.1 ms reference.
- Twenty centered repeats all seat, with pose delta 0, peak vial force 0.880 N, and deepest contact 0.87 mm.
- A Gaussian place error of 1 mm seats 49 of 60. A 2 mm error seats 18 of 60. Trusted seats are 39 and 13.
- The same 1 mm place error seats 14 of 30 when contact stiffness and friction change.
- Only the 0.12 rad close seats. A 2.5 mm held search seats the +2 mm x place and the +3 mm y rim. Both recovered seats press more than 1.5 mm.

### Separate runs

The first pass printed every label from one script. These runs were then repeated one experiment at a time. The structured write-up of each experiment is now in [EXPERIMENTS.md](EXPERIMENTS.md): the question, what stayed fixed, what changed, the result, the discussion, and the limit.

The dated notes above keep the history of those runs. The assumed-number sweep table is kept below, because it is the per-setting record for that sweep.

### Collision check and contact guardrail

- Holder opening, measured through the wall at mid-height: 8.25 mm to 8.42 mm. Body clearance is 0.75 mm. The hole is empty, and the wall is closed at radii 9 mm, 11 mm, and 13 mm.
- Rack opening: 8.51 mm to 8.81 mm. Body clearance is 1.01 mm. The well is empty, and the wall is closed at the same radii.
- When the vial is seated, its bottom is about 3 mm above the bench and its top is about 48 mm above the bench. The holder wall ends at 25 mm, so the cap stays above the holder. Cap clearance does not decide this seat.
- Nominal pick: the vial seats, the deepest contact is 0.87 mm between the rack floor and the vial body, the peak vial force is 0.88 N, and the vial does not touch any arm geom except the two pads. The guardrail flags an unstable step, penetration deeper than 1.5 mm, a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, contact with another arm geom, or a vial below the bench. The nominal pick has none of those flags.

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

## 2026-12-26

### Decisions

- MuJoCo is pinned to 4.2.0, and Python 3.11 is the minimum, because contact results change between MuJoCo releases. The project had allowed any release from 3.2 up.
- The original numbers stay as the record. Clean-install numbers are listed beside them under [Reproducibility](../README.md#reproducibility).
- The next step is the real SO-101, which is on hand. It starts with the [measurement sheet](MEASUREMENT_SHEET.md).

### Changes

- The inspector no longer shows sample values. Before a run it says not run, and it shows 0 real attempts until a real log exists.
- The inspector port can be set with `INSPECT_PORT`. The renderer starts only when the inspector runs.
- The rack and holder opening check is faster and gives the same results on all four wall shapes. The full test suite takes about 75 seconds.
- The README leads with the question and findings, and its three animations are WebP files.
- Five SO-101 mesh files that no model or script used were removed from `models/so101/assets`.

### Place batch by MuJoCo version

One run of the seven place offsets on each release, on Linux x86-64. Each cell is the label and the deepest contact in millimetres. The MuJoCo version behind the original record was not written down.

| MuJoCo | none | +3 mm x | −3 mm x | +3 mm y | −3 mm y | +6 mm x | +6 mm y |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.3.7 | dropped 6.70 | dropped 7.44 | dropped 6.72 | dropped 6.05 | dropped 6.38 | dropped 6.06 | dropped 6.03 |
| 3.4.0 | dropped 6.70 | dropped 7.44 | dropped 6.72 | dropped 6.05 | dropped 6.38 | dropped 6.06 | dropped 6.03 |
| 3.5.0 | dropped 6.30 | dropped 6.29 | dropped 6.10 | dropped 6.24 | dropped 6.39 | dropped 6.13 | dropped 6.31 |
| 3.6.0 | dropped 6.19 | dropped 6.22 | dropped 5.61 | dropped 6.00 | dropped 5.38 | dropped 5.98 | dropped 6.07 |
| 3.7.0 | dropped 6.86 | dropped 6.26 | dropped 6.92 | dropped 6.85 | dropped 6.82 | dropped 7.65 | dropped 7.58 |
| 3.8.0 | seated 1.23 | tilted 6.27 | tilted 6.21 | tilted 7.66 | tilted 6.50 | rim 1.23 | rim 1.23 |
| 3.9.0 | seated 2.96 | tilted 5.49 | tilted 4.99 | tilted 5.67 | tilted 2.93 | rim 1.09 | rim 1.09 |
| 3.10.0 | seated 3.04 | tilted 6.01 | tilted 5.54 | tilted 6.22 | tilted 5.17 | rim 1.09 | rim 1.09 |
| 3.11.0 | tilted 0.86 | tilted 6.17 | tilted 6.19 | rim 0.86 | tilted 6.11 | rim 0.86 | rim 0.86 |
| 3.12.0 | tilted 0.86 | tilted 6.17 | tilted 6.19 | rim 0.86 | tilted 6.11 | rim 0.86 | rim 0.86 |
| 3.13.0 | seated 0.87 | tilted 2.45 | tilted 2.33 | tilted 1.66 | seated 3.80 | rim 0.94 | rim 0.87 |
| 3.14.0 | seated 0.87 | rim 0.87 | seated 3.28 | tilted 6.46 | seated 4.55 | rim 0.87 | rim 1.02 |
| 3.15.0 | seated 0.87 | rim 1.08 | seated 2.28 | tilted 5.99 | seated 4.25 | rim 0.87 | rim 1.02 |
| 3.16.0 | seated 0.87 | tilted 5.24 | tilted 6.01 | seated 3.14 | tilted 5.27 | rim 0.87 | rim 1.01 |
| 3.17.0 | seated 0.87 | tilted 5.41 | tilted 1.64 | rim 1.58 | tilted 5.62 | rim 1.17 | rim 0.87 |
| 4.0.0 | seated 0.87 | tilted 5.73 | tilted 5.52 | tilted 1.61 | tilted 5.58 | rim 0.87 | rim 0.87 |
| 4.0.1 | seated 0.87 | tilted 6.37 | tilted 4.99 | seated 2.44 | tilted 6.37 | rim 0.87 | rim 0.87 |
| 4.1.0 | seated 0.87 | tilted 2.89 | tilted 5.47 | tilted 5.72 | tilted 5.60 | rim 0.87 | rim 0.87 |
| 4.2.0 | seated 0.87 | tilted 6.24 | tilted 5.76 | rim 0.90 | tilted 6.16 | rim 0.87 | rim 0.87 |

- The centered pick drops on 3.3.7 through 3.7.0, and tilts on 3.11.0 and 3.12.0.
- Only 3.17.0 and 4.2.0 give the same seven labels as the original record. Neither gives the same depths.

### Clean install on MuJoCo 4.2.0

Every experiment script was run once on Linux x86-64. A negative `deep_mm` is penetration.

<details>
<summary>Experiments 1, 4 to 7, and 10 to 18: run_experiments.py</summary>

```text
nominal: seated stage=done trustworthy=True
physics:
  default          seated   stage=done    trust=True deep_mm=-0.87
  timestep_1ms     seated   stage=done    trust=True deep_mm=-0.91
  timestep_0.5ms   seated   stage=done    trust=True deep_mm=-1.02
  stiff_contact    slipped  stage=lift    trust=True deep_mm=-1.31
  soft_contact     dropped  stage=carry   trust=False deep_mm=-11.66
  more_iterations  seated   stage=done    trust=True deep_mm=-0.87
  elliptic_cone    tilted   stage=place   trust=True deep_mm=-0.90
  noslip           tilted   stage=place   trust=False deep_mm=-5.16
stability: 6 stable, 1 changed
  offset=(0.0, 0.0) stable=True labels={'default': 'seated', 'timestep_1ms': 'seated', 'timestep_0.5ms': 'seated', 'more_iterations': 'seated'}
  offset=(0.003, 0.0) stable=True labels={'default': 'tilted', 'timestep_1ms': 'tilted', 'timestep_0.5ms': 'tilted', 'more_iterations': 'tilted'}
  offset=(-0.003, 0.0) stable=True labels={'default': 'tilted', 'timestep_1ms': 'tilted', 'timestep_0.5ms': 'tilted', 'more_iterations': 'tilted'}
  offset=(0.0, 0.003) stable=False labels={'default': 'rim', 'timestep_1ms': 'tilted', 'timestep_0.5ms': 'rim', 'more_iterations': 'rim'}
  offset=(0.0, -0.003) stable=True labels={'default': 'tilted', 'timestep_1ms': 'tilted', 'timestep_0.5ms': 'tilted', 'more_iterations': 'tilted'}
  offset=(0.006, 0.0) stable=True labels={'default': 'rim', 'timestep_1ms': 'rim', 'timestep_0.5ms': 'rim', 'more_iterations': 'rim'}
  offset=(0.0, 0.006) stable=True labels={'default': 'rim', 'timestep_1ms': 'rim', 'timestep_0.5ms': 'rim', 'more_iterations': 'rim'}
pose noise:
  noise_mm=0.0 seed=1 seated stage=done
  noise_mm=0.0 seed=2 seated stage=done
  noise_mm=0.0 seed=3 seated stage=done
  noise_mm=1.0 seed=1 dropped stage=carry
  noise_mm=1.0 seed=2 slipped stage=lift
  noise_mm=1.0 seed=3 slipped stage=lift
  noise_mm=2.0 seed=1 slipped stage=lift
  noise_mm=2.0 seed=2 slipped stage=lift
  noise_mm=2.0 seed=3 slipped stage=lift
  noise_mm=3.0 seed=1 slipped stage=lift
  noise_mm=3.0 seed=2 slipped stage=lift
  noise_mm=3.0 seed=3 slipped stage=lift
  noise_mm=5.0 seed=1 slipped stage=lift
  noise_mm=5.0 seed=2 slipped stage=lift
  noise_mm=5.0 seed=3 missed stage=grasp
fixture: {'seated': 4, 'tilted': 3} mouth_clear= True
  offset=(0.0, 0.0) seated stage=done
  offset=(0.003, 0.0) seated stage=done
  offset=(-0.003, 0.0) seated stage=done
  offset=(0.0, 0.003) tilted stage=place
  offset=(0.0, -0.003) seated stage=done
  offset=(0.006, 0.0) tilted stage=place
  offset=(0.0, 0.006) tilted stage=place
recovery:
  offset=(0.003, 0.0) first=tilted after=dropped seated=False
  offset=(0.0, 0.003) first=rim after=seated seated=True
  offset=(0.006, 0.0) first=rim after=seated seated=True
randomize: {'seated': 3, 'dropped': 4, 'tilted': 1}
sysid: matching frictions [0.3, 0.45, 0.6, 0.75] contact time 0.02 error_mm=0.000
observations agree: True
sim2real: waiting_for_real_runs
repeats: 0 changed ['seated', 'tilted', 'tilted', 'rim', 'tilted', 'rim', 'rim']
noise floor: 1e-06 0 changed ['seated', 'tilted', 'tilted', 'rim', 'tilted', 'rim', 'rim']
negative control: 0 changed ['seated', 'tilted', 'tilted', 'rim', 'tilted', 'rim', 'rim']
geometry nominal survives: True
  boxes_16     changed=0 labels=['seated', 'tilted', 'tilted', 'rim', 'tilted', 'rim', 'rim'] holder_closed=True
  boxes_32     changed=1 labels=['seated', 'tilted', 'tilted', 'tilted', 'tilted', 'rim', 'rim'] holder_closed=True
  capsules_24  changed=4 labels=['seated', 'seated', 'tilted', 'seated', 'tilted', 'tilted', 'tilted'] holder_closed=False
  spheres_24   changed=3 labels=['seated', 'tilted', 'tilted', 'tilted', 'tilted', 'tilted', 'tilted'] holder_closed=False
```

</details>

<details>
<summary>Experiment 9: run_sweep.py</summary>

```text
grasp_offset   (0.0, 0.0)       seated   deep_mm= -0.87 flags=[]
grasp_offset   (0.0005, 0.0)    slipped  deep_mm= -2.09 flags=['penetration']
grasp_offset   (0.001, 0.0)     slipped  deep_mm= -2.79 flags=['penetration']
grasp_offset   (0.0, 0.001)     slipped  deep_mm= -2.43 flags=['penetration']
grasp_offset   (0.002, 0.0)     slipped  deep_mm= -1.43 flags=[]
grasp_offset   (0.0, 0.002)     slipped  deep_mm= -3.74 flags=['penetration']
place_offset   (0.0, 0.0)       seated   deep_mm= -0.87 flags=[]
place_offset   (0.001, 0.0)     seated   deep_mm= -1.07 flags=[]
place_offset   (0.0, 0.001)     seated   deep_mm= -0.87 flags=[]
place_offset   (0.002, 0.0)     seated   deep_mm= -3.17 flags=['penetration']
place_offset   (0.003, 0.0)     tilted   deep_mm= -6.24 flags=['penetration']
vial_friction  0.3              seated   deep_mm= -0.87 flags=[]
vial_friction  0.6              seated   deep_mm= -0.87 flags=[]
vial_friction  0.9              seated   deep_mm= -0.88 flags=[]
closed_gripper 0.12             seated   deep_mm= -0.87 flags=[]
closed_gripper 0.115            dropped  deep_mm= -5.86 flags=['penetration']
closed_gripper 0.11             slipped  deep_mm= -2.92 flags=['penetration']
holder_hole    0.0076           rim      deep_mm= -0.87 flags=[] open_mm=7.60 closed=True
holder_hole    0.0078           seated   deep_mm= -1.62 flags=['penetration'] open_mm=7.80 closed=True
holder_hole    0.008            seated   deep_mm=  -1.2 flags=[] open_mm=8.01 closed=True
holder_hole    0.00825          seated   deep_mm= -0.87 flags=[] open_mm=8.25 closed=True
holder_hole    0.0085           seated   deep_mm= -0.87 flags=[] open_mm=8.51 closed=True
holder_hole    0.009            seated   deep_mm= -0.87 flags=[] open_mm=9.00 closed=True
vial_diameter  0.014            slipped  deep_mm= -2.09 flags=['penetration']
vial_diameter  0.0145           seated   deep_mm= -0.87 flags=[]
vial_diameter  0.015            seated   deep_mm= -0.87 flags=[]
vial_diameter  0.0155           dropped  deep_mm= -6.71 flags=['penetration']
vial_diameter  0.016            dropped  deep_mm= -4.21 flags=['penetration']
```

</details>

<details>
<summary>Experiments 19 to 24: run_contact_checks.py</summary>

```text
slide:
  pyramidal  heading=   0 error_deg= +0.00 travel_mm=126.7 bounce_mm=0.450
  pyramidal  heading=  15 error_deg=+11.52 travel_mm=141.7 bounce_mm=0.241
  pyramidal  heading=  30 error_deg= +9.70 travel_mm=168.0 bounce_mm=0.400
  pyramidal  heading=  45 error_deg= -0.00 travel_mm=179.3 bounce_mm=0.292
  elliptic   heading=   0 error_deg= -0.00 travel_mm=126.6 bounce_mm=0.477
  elliptic   heading=  15 error_deg= +0.10 travel_mm=129.6 bounce_mm=0.298
  elliptic   heading=  30 error_deg= +0.13 travel_mm=128.4 bounce_mm=0.348
  elliptic   heading=  45 error_deg= -0.00 travel_mm=126.6 bounce_mm=0.365
drag reference dt=0.0001 end_x=1.7365
  dt=0.002 end_x=1.7468 consistency=0.003578
  dt=0.001 end_x=1.7414 consistency=0.001877
  dt=0.0005 end_x=1.7393 consistency=0.000775
repeats: seated=20/20 labels={'seated': 20} pose_delta_m=0.000000 force=0.874 deep_mm=-0.87
insert:
  sigma_mm=1 seated=51/60 rate=0.850 wilson95=(0.739,0.919) trusted=43 labels={'seated': 51, 'tilted': 9} force=0.759-2.333
  sigma_mm=2 seated=21/60 rate=0.350 wilson95=(0.242,0.476) trusted=13 labels={'seated': 21, 'tilted': 33, 'rim': 6} force=0.878-3.921
contact random: seated=12/30 rate=0.400 wilson95=(0.246,0.577)
grasp lift:
  close=0.140 missed   stage=grasp  lifted=False force=0.387 trust=True
  close=0.130 dropped  stage=carry  lifted=True force=1.667 trust=False
  close=0.120 seated   stage=done   lifted=True force=0.874 trust=True
  close=0.115 dropped  stage=carry  lifted=True force=1.407 trust=False
  close=0.110 slipped  stage=lift   lifted=False force=3.684 trust=False
  close=0.100 slipped  stage=lift   lifted=False force=2.012 trust=False
search:
  offset=(0.001, 0.0) first=seated held=True after=seated seated=True attempts=1 trust=True deep_mm=-1.07 flags=[]
  offset=(0.0, 0.001) first=seated held=True after=seated seated=True attempts=1 trust=True deep_mm=-0.87 flags=[]
  offset=(0.002, 0.0) first=seated held=False after=seated seated=True attempts=5 trust=False deep_mm=-3.79 flags=['penetration']
  offset=(0.0, 0.002) first=seated held=False after=seated seated=True attempts=2 trust=False deep_mm=-2.32 flags=['penetration']
  offset=(0.003, 0.0) first=tilted held=False after=tilted seated=False attempts=3 trust=False deep_mm=-6.39 flags=['penetration']
  offset=(0.0, 0.003) first=rim held=False after=seated seated=True attempts=7 trust=False deep_mm=-4.25 flags=['penetration']
  offset=(0.006, 0.0) first=rim held=False after=rim seated=False attempts=2 trust=False deep_mm=-1.82 flags=['penetration']
  offset=(0.0, 0.006) first=rim held=False after=seated seated=True attempts=6 trust=False deep_mm=-3.64 flags=['penetration']
```

</details>
