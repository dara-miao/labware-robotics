# Experiments

Each experiment is written on its own. The record is the question, what stayed fixed, what changed, the result, the reading, and the limit. That is the usual methods write-up for a simulation study: one change, a stated sample, and a reading that stays inside that sample.

These runs use the same scripted pick. A seat still means the vial is in the hole, upright, and still there after release. A contact is trustworthy when the deepest penetration stays within 1.5 mm, the peak vial contact force stays within 20 N, the vial does not gain mechanical energy after the last pad contact, the vial stays above the bench, the step stays stable, and the vial touches only the pads, the rack, and the holder.

The question behind the runs is whether a failed seat is a real contact result or a simulator contact mistake, and which uncertain numbers decide whether the vial seats.

The tables below were checked on the current scene. Dated notes stay in [RESEARCH_LOG.md](RESEARCH_LOG.md). Number sources stay in [RESEARCH.md](RESEARCH.md).

## Method

### What each run holds fixed

- The SO-101, the 4 mL vial, the open rack, and the open holder.
- The scripted motion: move above the rack, lower, close, lift, carry, lower, open, and retreat.
- The seat check and the contact guardrail.
- One change at a time, except the domain-randomization batch, which draws several numbers together.

### Seat check

A place is seated only when all three are true:

- the vial is down in the holder hole
- the vial is upright
- the vial is still there after the gripper opens and the arm moves away

### Labels

| Label | Meaning |
| --- | --- |
| seated | In the hole, upright, and the gripper is clear |
| missed | The gripper never touched the vial |
| slipped | The gripper touched the vial, and the vial was not lifted |
| dropped | The vial was lifted, then lost before the place finished |
| rim | The vial ended near the holder, and it is not seated |
| tilted | The vial is not upright after release |
| unseated | The place failed in another way |

### Guardrail

Every attempt is checked for an unstable step, penetration deeper than 1.5 mm, a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, a vial touch with an arm geom other than the two pads, and a vial below the bench. A seated label is kept as a clean result only when those checks stay quiet. The 1.5 mm, 20 N, and 0.05 J/kg limits are project rules.

### How a result is scored

Most settings were run once. The place batch was repeated for the matched-repeat, noise-floor, and negative-control checks. Pose noise used three seeds. Randomization used eight episodes. A count from one run is a result of that run. It is not a success rate.

## Experiment 1. Nominal pick

**Question.** Does the centered pick seat the vial, and is that contact trustworthy?

**Held fixed.** The default scene, the default solver, and the centered grasp and place.

**Changed.** Nothing.

**Result.** Seated, stage done. The three seat checks passed. The deepest contact was 0.87 mm, between the rack floor and the vial body. The peak vial contact force was 0.88 N, between a pad and the vial body. After the last pad contact, the vial did not gain mechanical energy. The vial touched only the pads, the rack, and the holder. No guardrail flag.

**Reading.** The baseline seat is a clean contact. Later failures are compared with this run.

**Limit.** One centered attempt.

## Experiment 2. Place-offset batch

**Question.** Does the same motion still seat the vial when the place target is shifted by a few millimetres, and is each contact trustworthy?

**Held fixed.** The default scene and the scripted pick. Only the place target moved.

**Changed.** Place offsets of 3 mm and 6 mm in x and y.

**Result.**

| Place offset | Result | Deepest contact | Peak vial force | Trustworthy |
| --- | --- | --- | --- | --- |
| none | seated | 0.87 mm, rack floor and vial body | 0.880 N | yes |
| +3 mm in x | tilted | 5.20 mm, bench and vial | 1.037 N | no |
| −3 mm in x | tilted | 6.00 mm, bench and vial | 2.252 N | no |
| +3 mm in y | rim | 1.57 mm, pad and vial | 2.878 N | no |
| −3 mm in y | tilted | 5.54 mm, bench and vial | 1.217 N | no |
| +6 mm in x | rim | 0.87 mm | 1.004 N | yes |
| +6 mm in y | rim | 0.87 mm | 1.058 N | yes |

The batch ends with 1 seated, 3 tilted, and 3 rim. Peak vial force stayed between 0.880 N and 2.878 N. After the last pad contact, the energy gain stayed at or below 0.000554 J/kg. None of these attempts tripped the 20 N force limit or the 0.05 J/kg energy limit.

**Reading.** The centered place works. A 3 mm place error does not. The three tilted results sink into the bench during the fall, so those labels are not clean contact results. The two 6 mm rim results stay within 0.87 mm. The untrustworthy labels on this batch come from penetration deeper than 1.5 mm.

**Limit.** One run of each offset.

## Experiment 3. Collision openings

**Question.** Are the rack and holder holes open, and are the walls closed around them?

**Held fixed.** The current box walls: 16 holder segments and 12 rack segments.

**Changed.** Nothing in the motion. The openings were measured in the model.

**Result.** The holder opening measures 8.25 mm to 8.42 mm. The rack opening measures 8.51 mm to 8.81 mm. Both walls are closed around the hole, and both holes are empty.

**Reading.** The vial has to enter through an open hole. These openings come from the assumed hole sizes. They have not been measured on a printed rack or holder.

**Limit.** A model measurement, not a physical measurement.

## Experiment 4. Matched repeats

**Question.** Do the seven place-offset labels stay the same when the same batch is run again?

**Held fixed.** The default scene, the seven place offsets, and the guardrail.

**Changed.** Nothing. The same batch was run twice.

**Result.** Both runs ended seated, tilted, tilted, rim, tilted, rim, rim. Zero labels changed.

**Reading.** On this batch, the simulator is repeatable. A later change can be compared with this baseline attempt by attempt.

**Limit.** Two repeats of seven attempts. This is a repeatability check, not a success-rate study.

## Experiment 5. Noise floor

**Question.** How large a start change leaves the seven place-offset labels unchanged?

**Held fixed.** The default scene and the seven place offsets.

**Changed.** The vial start was nudged in x by 0.001 mm. Separate checks used 0.01 mm and 0.1 mm.

**Result.** The 0.001 mm nudge left all seven labels unchanged. The 0.01 mm nudge changed the +3 mm y label from rim to tilted. The 0.1 mm nudge dropped every attempt.

**Reading.** The noise floor for this batch is 0.001 mm. The grasp is narrower than a tenth of a millimetre of start error. A later claim that a change had no effect has a size: a change that moves no more labels than this floor is inside the noise of the start pose.

**Limit.** The nudge was only in x. The 0.01 mm and 0.1 mm checks were follow-ups, not the floor itself.

## Experiment 6. Negative control

**Question.** Does a change that cannot enter the contact move the seven place-offset labels?

**Held fixed.** The default scene and the seven place offsets.

**Changed.** A drawn bottle that does not collide was recolored.

**Result.** All seven labels stayed the same. The bottle's collision flags stayed off.

**Reading.** A visual-only change does not move the result. That is the negative control for this batch.

**Limit.** One visual change. It checks that a non-contact edit stays out of the labels. It does not check every visual prop.

## Experiment 7. Wall shape

**Question.** Do the place-offset labels stay the same when the rack and holder walls are built from another collision shape?

**Held fixed.** The inner hole radii, the scripted pick, and the seven place offsets.

**Changed.** The walls were rebuilt as 32 holder boxes and 24 rack boxes, as 24 holder capsules and 20 rack capsules, and as 24 holder sphere rings and 20 rack sphere rings.

**Result.** The inner hole stayed open, and the vial still fitted, on every variant. The centered seat stayed seated on every variant.

| Wall shape | Labels changed, of 7 | Labels | Inner wall closed at +1 mm and +3 mm |
| --- | --- | --- | --- |
| 16 holder boxes, 12 rack boxes | 0 | seated, tilted, tilted, rim, tilted, rim, rim | yes |
| 32 holder boxes, 24 rack boxes | 1 | seated, tilted, tilted, tilted, tilted, rim, rim | yes |
| 24 holder capsules, 20 rack capsules | 3 | seated, tilted, tilted, seated, tilted, tilted, tilted | yes |
| 24 holder sphere rings, 20 rack sphere rings | 3 | seated, tilted, tilted, tilted, tilted, tilted, tilted | yes |

The 32-box walls stay closed at the outer gap radii as well. The capsule and sphere walls stay closed 1 mm and 3 mm outside the opening, and they leave gaps at 5 mm outside the opening, where the outer surface is scalloped.

**Reading.** The centered seat survives the wall change. Several failed-place labels do not. The +3 mm y place is a rim on the current boxes and a tilt on the 32-box walls. The scene keeps the current boxes. A failed-place label from this batch is a result of this wall shape.

**Limit.** The capsule and sphere variants change the wall shape and the outer surface together. One batch of seven offsets.

## Experiment 8. Tipped-vial bench contact

**Question.** Can a smaller timestep or a stiffer bench contact bring the tipped-vial bench penetration within 1.5 mm, without losing the nominal seat?

**Held fixed.** The +3 mm x place, which tips the vial onto the bench. The nominal pick was checked after each bench change.

**Changed.** Timestep 1 ms and 0.5 ms. Bench contact time constant 0.010 s, 0.008 s, 0.004 s, 0.002 s, and 0.001 s.

**Result.** At the default 2 ms timestep, the +3 mm x tilt reaches 5.20 mm into the bench. At 1 ms and 0.5 ms, that tilt still sinks about 6.4 mm. A stiffer bench reduces the depth and leaves it above 1.5 mm. With bench time constant 0.002 s, the +3 mm x tilt reaches 2.49 mm. The nominal seat stays seated through that bench change.

**Reading.** The deep bench contact is not removed by a smaller timestep. A stiffer bench makes the impact shallower, and the contact is still deeper than the 1.5 mm rule. The scene keeps the default contact.

**Limit.** The timestep check used the +3 mm x tilt. The bench sweep kept the nominal seat, and it did not rerun the full place batch at every stiffness.

## Experiment 9. Assumed-number sweep

**Question.** Which assumed numbers decide whether the vial seats?

**Held fixed.** The default scene. One assumed number changed in each run.

**Changed.** Grasp offset, place offset, vial friction, closed gripper command, holder hole, and vial diameter.

**Result.** Each row is one scripted pick.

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

**Reading.** The grasp is narrow. A grasp offset of 0.5 mm slips. Closing the gripper past 0.12 rad drops or slips the vial. Vial friction from 0.3 to 0.9 still seats the centered place. With the 15 mm vial, a holder hole of 7.60 mm tips the vial, and holes from 7.80 mm to 9.00 mm still seat. A 14.0 mm vial slips on the lift. A 15.5 mm vial lifts, then drops during the carry. A seated label can still include a deep contact: the 2 mm place offset and the 0.9 vial friction both seat, and both reach about 3.2 mm on the holder floor.

The numbers that decided the nominal seat in this sweep are the grasp offset, the place offset, the closed gripper command, the vial diameter, and the holder hole.

**Limit.** One run of each setting.

## Experiment 10. Contact and solver tuning

**Question.** Does the centered seat stay seated when one contact or solver setting changes, and is the contact still trustworthy?

**Held fixed.** The centered pick. One setting changed in each run.

**Changed.** Timestep, solver iterations, contact stiffness, friction cone, and no-slip iterations.

**Result.**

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

**Reading.** A smaller timestep and more iterations do not change this seat. A stiff or soft contact loses the vial in the carry, and that contact is not trustworthy. The elliptic cone changes the place with a shallow contact, so that tilt can be a real contact result. The no-slip tilt includes a deep bench contact, so that label is not a clean miss.

Contact outcomes in robotics simulation can change with the contact model, the solver, and the timestep ([Le Lidec et al., 2024](https://arxiv.org/abs/2304.06372)). This check is here for that reason.

**Limit.** Each setting was checked on the centered pick only.

## Experiment 11. Label stability

**Question.** Do the seven place-offset labels stay the same when the timestep or the solver iteration count changes?

**Held fixed.** The default place offsets of 0, 3 mm, and 6 mm.

**Changed.** Timestep 1 ms, timestep 0.5 ms, and 200 solver iterations.

**Result.** All seven labels stayed the same at the default timestep, 1 ms, 0.5 ms, and 200 iterations: seated, tilted, tilted, rim, tilted, rim, rim.

A 1 mm place offset in x is outside that batch. At the default timestep it tilted, and the vial reached 5.09 mm into the bench. At 0.5 ms it seated, with 1.19 mm on the holder floor.

**Reading.** The 3 mm and 6 mm labels are stable across these settings. The 1 mm x tilt is not stable, and the default-timestep tilt includes a deep bench contact. That one failure depends on the timestep.

**Limit.** The seven-offset batch, plus one follow-up offset.

## Experiment 12. Pose noise

**Question.** How much error in the grasp and place targets can the scripted motion tolerate?

**Held fixed.** The default scene. The rack target and the holder target were each shifted by a seeded random amount.

**Changed.** Target noise of 0 mm, 1 mm, 2 mm, 3 mm, and 5 mm. Each size used three seeds.

**Result.**

| Target noise | Seeds | Result |
| --- | --- | --- |
| 0 mm | 3 | seated |
| 1 mm | 3 | slipped, stage lift |
| 2 mm | 3 | slipped, stage lift |
| 3 mm | 3 | slipped, stage lift |
| 5 mm | 3 | two slipped, one missed |

Seed 1 was then split into grasp noise only and place noise only. At 1 mm, the grasp draw was about 0.02 mm in x and 0.90 mm in y, and the vial dropped during the carry. The place draw of about 0.71 mm in x and 0.90 mm in y still seated. At 2 mm, grasp noise slipped on the lift, and place noise still seated.

**Reading.** A 1 mm error in the target is enough to lose the vial on the lift. The grasp is the first stage that breaks. A place error of about 1 mm, on its own, did not lose this seat. The slipped runs also sank more than 1.5 mm, so those labels are not clean contact results either.

Pose error of 1 mm to 2 mm is also used as a controlled disturbance in peg-in-hole tests ([Van Wyk et al., 2018](https://doi.org/10.1109/TRO.2018.2791591)).

**Limit.** Three seeds are enough to show that this grasp fails at 1 mm. They are not a success-rate study.

## Experiment 13. Lead-in holder

**Question.** Does a wider open mouth make the place easier, and do those seats stay trustworthy?

**Held fixed.** The lower hole stayed 8.25 mm. The same place-offset batch was used.

**Changed.** An open upper ring, 10.5 mm inside radius, was added above the holder.

**Result.** The mouth and the lower hole were measured, and both stayed empty. The place batch changed from 1 seated, 3 tilted, and 3 rim to 4 seated and 3 tilted. The centered place, the −3 mm x place, and both 3 mm y places seated. The +3 mm x place and both 6 mm places tipped.

None of those four seated runs stayed within 1.5 mm. The centered seat reached 2.20 mm on the holder floor. The −3 mm x seat reached 2.87 mm on the holder floor. The +3 mm y seat reached 2.54 mm between a pad and the vial. The −3 mm y seat reached 2.16 mm on the holder floor.

**Reading.** The lead-in changes several labels from rim or tilt to seated. Those new seats still press more than 1.5 mm into the holder floor or the pad. A better label count is not yet a trustworthy seat.

**Limit.** One lead-in size, one batch.

## Experiment 14. Recovery

**Question.** After a failed place, can one regrasp and a centered seat recover the vial?

**Held fixed.** The default holder. The retry used the vial pose after the first failure.

**Changed.** The first place used a 3 mm or 6 mm offset. After that failure, the arm tried one regrasp and a centered seat.

**Result.**

| First place | First label | After recovery |
| --- | --- | --- |
| +3 mm x | tilted | dropped |
| +3 mm y | rim | seated |
| +6 mm x | rim | seated |

Both recovered seats reached more than 1.5 mm on the holder floor, 3.05 mm and 2.64 mm. The first +6 mm x rim itself had been trustworthy, at 0.87 mm.

**Reading.** A vial left on the rim can be picked again and seated. A vial that has already tipped is not recovered by this motion. The recovered seat is not yet a clean contact.

**Limit.** Three first-place failures, one retry each.

## Experiment 15. Domain randomization

**Question.** Does the scripted pick stay seated when mass, friction, damping, delay, pose, camera, and light are drawn together?

**Held fixed.** Eight episodes, seed 7, with the ranges already used by the randomization tool.

**Changed.** Vial mass, vial friction, pad friction, joint damping, actuator delay, rack and holder pose, camera pose, and light, drawn together.

**Result.** Episode 0 seated and stayed trustworthy. Episodes 1, 2, 4, and 5 dropped the vial during the carry. Episodes 3, 6, and 7 tipped at the place. Only episode 0 had no contact flag.

Delay and rack shift were then changed one at a time, with the controller given the rack pose. A 4 ms delay tipped the vial. Delays of 8 ms and 12 ms still seated. Rack shifts of 1 mm and 2 mm still seated.

**Reading.** The combined draw usually loses the seat. Delay alone does not explain that, because a longer delay still seated. A 2 mm rack shift alone also still seated. The combined failure is not yet assigned to one number. The camera and light changes do not enter the contact check, because this controller does not use the image.

Randomizing mass, friction, delay, and pose is a standard way to test whether a simulated result depends on one guessed set of numbers ([Peng et al., 2018](https://arxiv.org/abs/1710.06537); [Muratore et al., 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9038844/)). Those papers use randomization to train a controller. This batch uses it only as a robustness check of the scripted pick.

**Limit.** Eight episodes show that the combined draw usually loses the seat. They do not estimate a success rate.

## Experiment 16. System identification

**Question.** Can a recorded motion recover a contact number?

**Held fixed.** The default scene. The lift height was recorded, then replayed at five vial frictions. A separate drop into the holder was replayed at three contact time constants.

**Changed.** Vial friction, then the contact time constant.

**Result.** Friction 0.3, 0.45, 0.6, and 0.75 all matched the lift height. Friction 0.9 changed the height by 1.22 mm on average, and the pick still seated. The drop matched the scene time constant of 0.02 s. Time constants of 0.008 s and 0.04 s both left a height error.

**Reading.** The lift recording does not identify one vial friction. The drop recording does identify the contact time constant. Both recordings were made in this same simulator. The fit shows which number the recorded motion can recover. It does not identify a real vial or a real contact.

A contact parameter is identifiable only when the motion excites it ([Fazeli et al., 2017](https://journals.sagepub.com/doi/10.1177/0278364917698749)). The lift height does not excite vial friction inside 0.3 to 0.75.

**Limit.** Simulator recordings only.

## Experiment 17. Privileged signals and sensor signals

**Question.** After a seated pick, do the privileged view and the sensor view give the same seat check?

**Held fixed.** The nominal pick. Both views use the same three-part seat check.

**Changed.** The privileged view used the exact pose and the contact force. The sensor view used joint positions and a vial pose with no added noise, then with 3 mm of noise.

**Result.** After the seat, both views scored the vial as seated. With 3 mm of sensor noise, this one draw still agreed.

**Reading.** The two views can share the seat check. One noisy draw is not a noise study. The seat window is 4 mm, so a 3 mm pose error can still fall inside it.

**Limit.** One seated pick, and one noisy draw.

## Experiment 18. Sim to real

**Question.** Can a real SO-101 attempt be scored with the same seat check?

**Held fixed.** The three-part seat check: in the hole, upright, and released.

**Changed.** Nothing on the real arm yet.

**Result.** The comparison is waiting for real runs. The simulated place batch is seated, tilted, tilted, rim, tilted, rim, rim. The real log still needs the label, the stage, the success checks, the vial position, the upright score, and the release. The measurement list is in [MEASUREMENT_SHEET.md](MEASUREMENT_SHEET.md).

**Reading.** The path is ready on the simulation side. No real attempt has been compared yet. A simulated seat is not yet a real seat.

Contact in a manipulation simulator can disagree with the real arm even when the commanded motion is the same ([Collins, Howard, and Leitner, 2019](https://arxiv.org/abs/1811.01484)). Laboratory vial insertion is usually scored on repeated real attempts, with success meaning the vial is fully inserted before release ([Butterworth et al., 2023](https://arxiv.org/abs/2307.00671)). This project uses the same kind of release check.

**Limit.** No real SO-101 attempt has been compared yet.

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
