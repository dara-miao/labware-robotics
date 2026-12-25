# Experiments

These runs use the same scripted pick. A seat still means the vial is in the hole, upright, and still there after release. A contact is trustworthy when the deepest penetration stays within 1.5 mm, the vial stays above the bench, and the vial touches only the pads, the rack, and the holder.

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

## Label stability

The default place-offset batch was repeated at the default timestep, 1 ms, 0.5 ms, and with more solver iterations. All seven labels stayed the same: seated, tilted, tilted, rim, tilted, rim, rim.

## Pose noise

The grasp and place targets were shifted by a random amount up to the listed size.

| Target noise | Seeds | Result |
| --- | --- | --- |
| 0 mm | 3 | seated |
| 1 mm | 3 | slipped, stage lift |
| 2 mm | 3 | slipped, stage lift |
| 3 mm | 3 | slipped, stage lift |
| 5 mm | 3 | two slipped, one missed |

A 1 mm error in the target is enough to lose the vial on the lift. The grasp is the first stage that breaks.

## Lead-in holder

The lower hole stays the 8.25 mm opening. An open upper ring, 10.5 mm inside radius, sits above it. The mouth stays empty.

The same place-offset batch changes from 1 seated, 3 tilted, and 3 rim to 4 seated and 3 tilted. The centered place still seats. The −3 mm x offset and both 3 mm y offsets now seat. The +3 mm x offset and both 6 mm offsets still tip.

## Recovery

After a failed place, the arm tries one regrasp and a centered seat.

| First place | First label | After recovery |
| --- | --- | --- |
| +3 mm x | tilted | dropped |
| +3 mm y | rim | seated |
| +6 mm x | rim | seated |

A vial left on the rim can be picked again and seated. A vial that has already tipped is not recovered by this motion.

## Domain randomization

Eight episodes draw vial mass, vial friction, pad friction, joint damping, actuator delay, rack and holder pose, camera pose, and light. One episode seats. Four drop the vial. Three tip it. The scripted motion does not stay seated across that combined range. The camera and light changes do not enter the contact check.

## System identification

The recorded lift height matches vial friction 0.3, 0.45, 0.6, and 0.75. Friction 0.9 changes the height trace. The lift recording does not pick one friction inside the matching set. The scene value, 0.6, is inside that set.

A drop into the holder does identify the contact time constant. The recorded drop matches 0.02 s. A 0.008 s contact and a 0.04 s contact both leave a height error.

## Privileged signals and sensor signals

The privileged view includes the exact vial pose, the contact force, and the penetration. The sensor view includes the joint positions and a noisy vial pose, and it does not include the contact force. Both views use the same three-part seat check. With no pose noise, they agree on the seated vial.

## Sim to real

The real comparison is waiting for SO-101 runs. The real log needs the label, the stage, the success checks, the vial position, the upright score, and whether the gripper has released. The measurement list is in [MEASUREMENT_SHEET.md](MEASUREMENT_SHEET.md).
