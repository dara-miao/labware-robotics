# Research notes

Every size used in the scene is marked sourced, borrowed, or assumed.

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
| Capacity | 4 mL | sourced | Chemglass / Wheaton 4 mL vial listings, 15 mm OD x 45 mm height |
| Body outer diameter | 15 mm | sourced | same |
| Capped height | 45 mm | sourced | Chemglass lists the 15 x 45 mm vial with cap |
| Cap outer diameter | 16 mm | borrowed | 13-425 cap listings give about 15.2 to 16.3 mm |
| Cap height | 10 mm | borrowed | same listings, about 10 mm |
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
