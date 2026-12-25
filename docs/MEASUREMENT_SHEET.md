# Measurement sheet

Measure these on the real bench before comparing a real attempt with the simulation. Mark each number measured, borrowed, or still assumed. The simulation values below are the current scene numbers.

| Item | Simulation value | Real value | Status |
| --- | --- | --- | --- |
| Vial mass | 12 g |  | assumed |
| Vial body diameter | 15 mm |  | sourced from a listing |
| Vial cap diameter | 16 mm |  | borrowed |
| Cap height | 10 mm |  | assumed |
| Capped height | 45 mm |  | sourced from a listing |
| Rack well diameter | 17 mm |  | assumed |
| Holder hole diameter | 16.5 mm |  | assumed |
| Holder wall height | 22 mm |  | assumed |
| Closed gripper command | 0.12 rad |  | assumed |
| Pad friction | 1.2 |  | assumed |
| Vial friction | 0.6 |  | assumed |

For each real attempt, record:

- vial position after the arm has moved away
- upright score, from the vial axis
- whether the gripper is clear of the vial
- the stage that failed, if the vial is not seated
- a short video or joint log of the same motion

Score the seat with the same three checks used in simulation:

- the vial is down in the holder hole
- the vial is upright
- the vial is still there after the gripper opens and the arm moves away

Save the attempts as `data/real_trials.jsonl`, one JSON object per line, with `label`, `stage`, `success`, `vial_pos`, `upright`, and `released`.
