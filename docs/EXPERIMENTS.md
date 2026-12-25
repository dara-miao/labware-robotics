# Experiments

These runs use the same scripted pick. A seat still means the vial is in the hole, upright, and still there after release. A contact is trustworthy when the deepest penetration stays within 1.5 mm, the peak vial contact force stays within 20 N, the vial does not gain mechanical energy after the last pad contact, the vial stays above the bench, the step stays stable, and the vial touches only the pads, the rack, and the holder.

The question behind the runs is whether a failed seat is a real contact result or a simulator contact mistake, and which uncertain numbers decide whether the vial seats.

Each experiment changes one thing, or one named set of things, and keeps the rest of the scene fixed. The tables below were checked again on the current scene. The full per-attempt notes are in [RESEARCH_LOG.md](RESEARCH_LOG.md).

## What each run holds fixed

- The SO-101, the 4 mL vial, the open rack, and the open holder.
- The scripted motion: move above the rack, lower, close, lift, carry, lower, open, and retreat.
- The seat check and the contact guardrail.
- One change at a time, except the domain-randomization batch, which draws several numbers together.

A seated label is kept only with the contact reading. A seat that sinks more than 1.5 mm is reported as seated and not trustworthy. The 1.5 mm, 20 N, and 0.05 J/kg limits are project rules. They are listed in [RESEARCH.md](RESEARCH.md).

## Nominal pick

The centered pick seats the vial. The three seat checks pass. The deepest contact is 0.87 mm, between the rack floor and the vial body. The peak vial contact force is 0.88 N, between a pad and the vial body. After the last pad contact, the vial does not gain mechanical energy. The vial touches only the pads, the rack, and the holder. Later failures are compared with this run.

## Place-offset batch

The same motion is repeated with the place target shifted by 3 mm or 6 mm.

| Place offset | Result | Deepest contact |
| --- | --- | --- |
| none | seated | 0.87 mm |
| +3 mm in x | tilted | 5.20 mm, bench and vial |
| −3 mm in x | tilted | 6.00 mm, bench and vial |
| +3 mm in y | rim | 1.57 mm, pad and vial |
| −3 mm in y | tilted | 5.54 mm, bench and vial |
| +6 mm in x | rim | 0.87 mm |
| +6 mm in y | rim | 0.87 mm |

The batch ends with 1 seated, 3 tilted, and 3 rim. The centered place works. A 3 mm place error does not. The three tilted results sink into the bench during the fall, so those labels are not clean contact results. The two 6 mm rim results stay within 0.87 mm.

On this batch, the peak vial contact force stays between 0.88 N and 2.88 N. After the last pad contact, the energy gain stays at or below 0.00055 J/kg. None of these attempts trips the 20 N force limit or the 0.05 J/kg energy limit. The untrustworthy labels on this batch come from penetration deeper than 1.5 mm.

## Collision check

The holder opening measures 8.25 mm to 8.42 mm. The rack opening measures 8.51 mm to 8.81 mm. Both walls are closed around the hole, and both holes are empty. These openings come from the assumed hole sizes in the model. They have not been measured on a printed rack or holder.

## Matched repeats, noise floor, and negative control

The same seven place offsets were run twice. All seven labels stayed the same: seated, tilted, tilted, rim, tilted, rim, rim. The simulator is repeatable on this batch.

The vial start was then nudged by 0.001 mm in x. All seven labels stayed the same. That nudge is the noise floor for this batch. A 0.01 mm nudge, checked separately, changed the +3 mm y label from rim to tilted. A 0.1 mm nudge dropped every attempt. The grasp is narrower than a tenth of a millimetre of start error.

A drawn bottle that does not collide was then recolored, and the same seven offsets were run again. All seven labels stayed the same. A change that cannot enter the contact does not move the result.

## Wall shape

The rack and holder walls were rebuilt with another collision shape, and the same seven place offsets were run again. The inner hole stayed open, and the vial still fitted, on every variant. The centered seat stayed seated on every variant.

| Wall shape | Labels changed, of 7 | Labels | Inner wall closed at +1 mm and +3 mm |
| --- | --- | --- | --- |
| 16 holder boxes, 12 rack boxes | 0 | seated, tilted, tilted, rim, tilted, rim, rim | yes |
| 32 holder boxes, 24 rack boxes | 1 | seated, tilted, tilted, tilted, tilted, rim, rim | yes |
| 24 holder capsules, 20 rack capsules | 3 | seated, tilted, tilted, seated, tilted, tilted, tilted | yes |
| 24 holder sphere rings, 20 rack sphere rings | 3 | seated, tilted, tilted, tilted, tilted, tilted, tilted | yes |

The 32-box walls stay closed at the outer gap radii as well. The capsule and sphere walls stay closed 1 mm and 3 mm outside the opening, and they leave gaps at 5 mm outside the opening, where the outer surface is scalloped. Those two variants change the wall shape and the outer surface together.

The centered seat survives the wall change. Several failed-place labels do not. The +3 mm y place is a rim on the current boxes and a tilt on the 32-box walls. The scene keeps the current boxes. A failed-place label from this batch is a result of this wall shape.

A smaller timestep does not remove the tipped-vial bench contact. At 1 ms and 0.5 ms, the +3 mm x tilt still sinks about 6.4 mm into the bench. A stiffer bench contact reduces that depth and leaves it above 1.5 mm. With bench time constant 0.002 s, the +3 mm x tilt reaches 2.49 mm. The nominal seat stays seated through that bench change. The scene keeps the default contact.

## Assumed-number sweep

Each row is one scripted pick. The grasp is narrow. A grasp offset of 0.5 mm slips. Closing the gripper past 0.12 rad drops or slips the vial. Vial friction from 0.3 to 0.9 still seats the centered place. With the 15 mm vial, a holder hole of 7.60 mm tips the vial, and holes from 7.80 mm to 9.00 mm still seat. A 14.0 mm vial slips on the lift. A 15.5 mm vial lifts, then drops during the carry.

A seated label can still include a deep contact. A 2 mm place offset in x seats and reaches 3.20 mm on the holder floor. Vial friction 0.9 seats and reaches 3.28 mm on the holder floor.

The numbers that decided the nominal seat in this sweep are the grasp offset, the place offset, the closed gripper command, the vial diameter, and the holder hole.

## Contact and solver tuning

The centered place under each setting:

| Setting | Label | Stage | Trustworthy | Deepest contact |
| --- | --- | --- | --- | --- |
| default | seated | done | yes | 0.87 mm |
| timestep 1 ms | seated | done | yes | 0.91 mm |
| timestep 0.5 ms | seated | done | yes | 1.02 mm |
| more solver iterations | seated | done | yes | 0.87 mm |
| stiff contact | dropped | carry | no | 2.66 mm |
| soft contact | dropped | carry | no | 11.95 mm |
| elliptic friction cone | tilted | place | yes | 0.90 mm |
| no-slip iterations | tilted | place | no | 4.90 mm |

The default, smaller timesteps, and extra iterations keep the seat. A stiffer or softer contact drops the vial during the carry and sinks into the scene, so those labels are not trustworthy. The elliptic cone tips the vial with a shallow contact. That label can be a real contact result. The no-slip setting also tips the vial, and the contact is deep, so that label is not trustworthy.

Contact outcomes in robotics simulation can change with the contact model, the solver, and the timestep ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)). This check is here for that reason. Each setting was run once, on the centered pick.

## Label stability

The default place-offset batch was repeated at the default timestep, 1 ms, 0.5 ms, and with more solver iterations. All seven labels stayed the same: seated, tilted, tilted, rim, tilted, rim, rim.

A 1 mm place offset in x is outside that batch, and it is not stable. At the default timestep it tilted, and the vial reached 5.09 mm into the bench. At 0.5 ms it seated, with 1.19 mm on the holder floor. That one failure depends on the timestep.

## Pose noise

The grasp and place targets were shifted by a random amount up to the listed size. Each size used three seeds.

| Target noise | Seeds | Result |
| --- | --- | --- |
| 0 mm | 3 | seated |
| 1 mm | 3 | slipped, stage lift |
| 2 mm | 3 | slipped, stage lift |
| 3 mm | 3 | slipped, stage lift |
| 5 mm | 3 | two slipped, one missed |

A 1 mm error in the target is enough to lose the vial on the lift. The grasp is the first stage that breaks.

Seed 1 was then split into grasp noise only and place noise only. At 1 mm, the grasp draw was about 0.02 mm in x and 0.90 mm in y, and the vial dropped during the carry. The place draw of about 0.71 mm in x and 0.90 mm in y still seated. At 2 mm, grasp noise slipped on the lift, and place noise still seated.

Pose error of 1 mm to 2 mm is also used as a controlled disturbance in peg-in-hole tests ([Van Wyk et al., 2018](https://doi.org/10.1109/TRO.2018.2791591)). Three seeds are enough to show that this grasp fails at 1 mm. They are not a success-rate study.

## Lead-in holder

The lower hole stays the 8.25 mm opening. An open upper ring, 10.5 mm inside radius, sits above it. The mouth stays empty.

The same place-offset batch changes from 1 seated, 3 tilted, and 3 rim to 4 seated and 3 tilted. The centered place still seats. The −3 mm x offset and both 3 mm y offsets now seat. The +3 mm x offset and both 6 mm offsets still tip.

None of those four seated runs stayed within 1.5 mm. The centered seat reached 2.20 mm on the holder floor. The −3 mm x seat reached 2.87 mm on the holder floor. The +3 mm y seat reached 2.54 mm between a pad and the vial. The −3 mm y seat reached 2.16 mm on the holder floor. The lead-in changes the labels, and those new seats are not yet trustworthy contacts.

## Recovery

After a failed place, the arm tries one regrasp and a centered seat.

| First place | First label | After recovery |
| --- | --- | --- |
| +3 mm x | tilted | dropped |
| +3 mm y | rim | seated |
| +6 mm x | rim | seated |

A vial left on the rim can be picked again and seated. A vial that has already tipped is not recovered by this motion. Both recovered seats reached more than 1.5 mm on the holder floor, 3.05 mm and 2.64 mm.

## Domain randomization

Eight episodes draw vial mass, vial friction, pad friction, joint damping, actuator delay, rack and holder pose, camera pose, and light. One episode seats. Four drop the vial. Three tip it. The scripted motion does not stay seated across that combined range. The camera and light changes do not enter the contact check, because this controller does not use the image.

Delay and rack shift were then changed one at a time, with the controller given the rack pose. A 4 ms delay tipped the vial. Delays of 8 ms and 12 ms still seated. Rack shifts of 1 mm and 2 mm still seated. The combined failure is not yet assigned to one number.

Randomizing mass, friction, delay, and pose is a standard way to test whether a simulated result depends on one guessed set of numbers ([Peng et al., 2018](https://arxiv.org/abs/1710.06537); [Muratore et al., 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9038844/)). Those papers use randomization to train a controller. This batch uses it only as a robustness check of the scripted pick. Eight episodes show that the combined draw usually loses the seat. They do not estimate a success rate.

## System identification

The recorded lift height matches vial friction 0.3, 0.45, 0.6, and 0.75. Friction 0.9 changes the height trace. The lift recording does not pick one friction inside the matching set. The scene value, 0.6, is inside that set.

A drop into the holder does identify the contact time constant. The recorded drop matches 0.02 s. A 0.008 s contact and a 0.04 s contact both leave a height error.

Both recordings were made in this same simulator. The fit shows which number the recorded motion can recover. It does not identify a real vial or a real contact. A contact parameter is identifiable only when the motion excites it ([Fazeli et al., 2017](https://journals.sagepub.com/doi/10.1177/0278364917698749)). The lift height does not excite vial friction inside 0.3 to 0.75.

## Privileged signals and sensor signals

The privileged view includes the exact vial pose, the contact force, and the penetration. The sensor view includes the joint positions and a noisy vial pose, and it does not include the contact force. Both views use the same three-part seat check. With no pose noise, they agree on the seated vial. One draw with 3 mm of sensor noise also agreed. The seat window is 4 mm, so that one draw is not a noise study.

## Sim to real

The real comparison is waiting for SO-101 runs. The real log needs the label, the stage, the success checks, the vial position, the upright score, and whether the gripper has released. The measurement list is in [MEASUREMENT_SHEET.md](MEASUREMENT_SHEET.md).

A simulated seat is not yet a real seat. Contact in a manipulation simulator can disagree with the real arm even when the commanded motion is the same ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)). Laboratory vial insertion is also usually scored on repeated real attempts, with success meaning the vial is fully inserted before release ([Butterworth et al., 2023](https://arxiv.org/abs/2307.00671)). This project uses the same kind of release check, and it still needs the real attempts.

## What these runs support

- The centered simulated pick seats, and that contact stays within 0.87 mm. The peak vial force on that run is 0.88 N.
- The grasp is the narrow part of the motion. A 0.5 mm grasp offset, or 1 mm of target noise, loses the vial. A 0.1 mm start nudge also drops the vial.
- A 3 mm or 6 mm place offset does not seat in the default batch.
- The seven place-offset labels stay the same on a repeat, on a 0.001 mm start nudge, and after a visual-only color change.
- The 3 mm and 6 mm labels stay the same when the timestep or the solver iteration count changes. A 1 mm place offset in x does not.
- The centered seat stays seated when the wall shape changes. Several failed-place labels change with the wall shape.
- A better seat count is not enough. The lead-in seats and the recovered seats still press more than 1.5 mm.
- The scripted pick does not stay seated when mass, friction, delay, and pose are drawn together.
- On the current place batch, the force and energy checks stay quiet. The untrustworthy labels on that batch are deep penetrations.

## Limits

- Most settings were run once. The place batch was repeated for the matched-repeat, noise-floor, and negative-control checks. Pose noise used three seeds. Randomization used eight episodes.
- The 1.5 mm trust limit, the 20 N force limit, the 0.05 J/kg energy limit, the 4 mm hole window, and the 0.95 upright score are project rules. They are listed in [RESEARCH.md](RESEARCH.md).
- The capsule and sphere walls leave gaps on the outer surface. Those two variants are a shape check, and they are not a closed cup in the same sense as the box walls.
- No real SO-101 attempt has been compared yet.
- The system-identification traces come from this simulator.

To repeat the runs:

```bash
.venv/bin/python scripts/run_experiments.py
.venv/bin/python scripts/run_sweep.py
.venv/bin/python scripts/run_trials.py
.venv/bin/python scripts/run_checks.py
```
