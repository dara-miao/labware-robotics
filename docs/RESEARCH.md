# Research notes

Every size used in the scene is marked sourced, borrowed, or assumed. A simulated reading is a MuJoCo value. A sample value is a placeholder on the inspector until a run or a real log fills it.

## Arm

| Item | Value | Status | Source |
| --- | --- | --- | --- |
| Robot | SO-101 follower | sourced | [Hugging Face SO-101 docs](https://huggingface.co/docs/lerobot/so101), [SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) |
| Model file | `so101_new_calib.xml` | sourced | SO-ARM100 `Simulation/SO101`. Mesh path changed from `assets` to `so101/assets` so the bench scene can include it. |
| Joints | 5 arm joints + gripper | sourced | same model |
| Base collision | omitted in the official model | sourced | SO-ARM100 simulation README: base collision meshes were removed because of bad contact |

## Vial

| Item | Value | Status | Source |
| --- | --- | --- | --- |
| Capacity | 4 mL | sourced | [Chemglass CG-4900-01](https://chemglass.com/sample-vials-clear-ptfe-lined-caps-lab-pac?sku=CG-4900-01), [Wheaton W009294](https://www.dwk.com/na/wheaton-standard-screw-thread-sample-vial): 4 mL, 15 mm OD x 45 mm height, 13-425 |
| Body outer diameter | 15 mm | sourced | same listings |
| Capped height | 45 mm | sourced | Chemglass lists the 15 x 45 mm vial with the cap on |
| Cap outer diameter | 16 mm | borrowed | [Wheaton 13-425 dropping-bottle cap](https://www.dwk.com/na/wheaton-dropping-bottle-caps-13-425-black-w012876ra) lists diameter 16 mm. The cap on the Chemglass vial was not measured. |
| Cap height | 10 mm | assumed | The scene uses 10 mm so the capped vial stays 45 mm. That Wheaton dropping-bottle cap lists height 20 mm, which is a different closure. The seated cap height has not been measured. |
| Body height below the cap | 35 mm | assumed | split so body + cap = 45 mm |
| Mass | 12 g | assumed | empty glass vial, not weighed |

## Rack and holder

| Item | Value | Status |
| --- | --- | --- |
| Rack well radius | 8.5 mm | assumed |
| Rack well depth | 10 mm | assumed |
| Holder hole radius | 8.25 mm | assumed |
| Holder wall height | 22 mm | assumed |
| Holder floor thickness | 3 mm | assumed |
| Rack and holder friction | 0.8 | assumed |
| Vial body friction | 0.6 | assumed |
| Cap friction | 0.7 | assumed |

The holder hole is wider than the 15 mm vial body and close to the 16 mm cap. When the vial is seated, the cap stays above the holder wall, so the seat depends on the body entering the hole.

The rack well and the holder cup are drawn with the same geoms that collide. A solid visual cylinder used to cover the holder hole, so the picture showed a closed tube while the contact hole was hidden. That cover is gone. The holder wall is 16 box segments, and the rack wall is 12.

## Grasp pads

| Item | Value | Status |
| --- | --- | --- |
| Pad shape | sphere, radius 4 mm | assumed |
| Pad friction | 1.2 | assumed |
| Closed gripper command | 0.12 rad | assumed, chosen so the pads hold the vial |
| Jaw mesh collision | off | assumed modelling choice |

The official SO-101 jaw meshes are kept for the picture. Their contact slipped during the lift and penetrated the vial, so the grasp uses the pads.

## Inspector numbers

The browser inspector reads the live MuJoCo state. A depth, a pose, or a yes/no seat check is a simulation reading. A cutoff used to turn that reading into trustworthy, upright, or in the hole is a project rule. Idle failure-label and sim-to-real fields marked sample are placeholders.

| Number on the inspector | What it is | Status | Source |
| --- | --- | --- | --- |
| Deepest contact | The most negative MuJoCo `contact.dist` seen so far, shown in millimetres | simulated | [MuJoCo computation](https://mujoco.readthedocs.io/en/stable/computation/#contact): contact distance is positive when separated, zero when touching, and negative when penetrating. [mjContact.dist](https://mujoco.readthedocs.io/en/stable/APIreference/APItypes.html#mjcontact) |
| Deepest pair | The two geom names on that contact | simulated | same MuJoCo contact record |
| Trustworthy, 1.5 mm | Deepest penetration stays within 1.5 mm, the peak vial force stays within 20 N, the post-release energy gain stays within 0.05 J/kg, the step stays stable, and the vial stays above the bench | assumed | Chosen for this project. MuJoCo does not define these trust limits. The nominal pick measured 0.87 mm between the rack floor and the vial body, and 0.88 N peak vial force. |
| Peak vial force, 20 N | Sum of the normal contact forces on the vial in one step | assumed | Chosen for this project. On the current place batch the peak stayed between 0.88 N and 2.88 N. The SO-101 actuator force range in the model is 3.35 N·m, which is a joint torque, not a contact-force limit. |
| Energy gain, 0.05 J/kg | After the last pad contact, the rise in `0.5 v^2 + g z` at the vial center of mass | assumed | Chosen for this project. On the current place batch the gain stayed at or below 0.00055 J/kg. The check uses the center of mass, because the vial bottom can rise while the vial tips. |
| Below the bench | Vial height below -1 mm | assumed | Project rule |
| In the hole | Horizontal error under 4 mm, and vial height between 1 mm and 10 mm | assumed | Project rule. The holder hole radius, 8.25 mm, is also assumed. |
| Upright | The vial axis score is above 0.95 | assumed | Project rule. 0.95 is about 18 degrees from vertical. |
| Released | Neither grasp pad is touching the vial | simulated | Pad contact in the current MuJoCo state |
| Label and stage | seated, missed, slipped, dropped, rim, tilted, or unseated, and the stage that broke | simulated | Computed from the grasp, lift, carry, and the seat check after release |
| Sensor agrees | The privileged seat check and a sensor seat check give the same seated result | simulated | The sensor view adds up to 3 mm of pose noise. That 3 mm is assumed. |
| Idle label, stage, and reason | seated, done, sample seat | sample | Shown only until a run finishes |
| Idle sim-to-real fields | sample comparison, and 8 sample real attempts | sample | The real log is empty. `real_attempts` is 0 until `data/real_trials.jsonl` exists. |
| Pose error, 0 mm to 5 mm | Random shift of the grasp and place targets | assumed | Control range chosen for the inspector |

On reset, the inspector places the vial in the rack and reads contacts before the vial settles. That idle depth can show 0.00 mm. After the vial settles in the rack, the rack-floor contact is about 0.05 mm.

The experiment guardrail also flags a vial touch with an arm geom other than the two pads, a peak vial force above 20 N, a post-release energy gain above 0.05 J/kg, and an unstable step. The browser inspector uses that same guardrail. A finished nominal run still reports no flags.

The rack and holder openings were measured in the model: holder 8.25 mm to 8.42 mm, rack 8.51 mm to 8.81 mm. Those openings come from the assumed hole sizes, not from a physical rack or holder.

Each experiment is written on its own in [EXPERIMENTS.md](EXPERIMENTS.md). The numbers above are the sources and the project rules those experiments use.
