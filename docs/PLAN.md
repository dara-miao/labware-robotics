# Plan

## Done: the simulation

- **Scene:** an SO-101 at a lab bench, with a rack, a capped vial, and a holder whose drawn walls are the walls that collide.
- **Pick:** a scripted pick and place that seats the vial from the nominal pose.
- **Scoring:** an outcome label for every attempt, and a guardrail for contacts that cannot be trusted.
- **Experiments:** 24 write-ups in [EXPERIMENTS.md](EXPERIMENTS.md). All but the real-arm comparison have results.
- **Inspector:** a browser view of the contact, the seat check, the failure stage, and the real-arm status.

## Next: the real SO-101

The arm is on hand. Repeat the same task with the same vial, rack, and holder:

1. Fill in the [measurement sheet](MEASUREMENT_SHEET.md), and replace the assumed numbers.
2. Run the same scripted pick, and score it with the same seat check.
3. Compare the real failures with the simulated ones.

## Still open in simulation

- A tipped vial sinks more than 1.5 mm into the bench.
- Some failed-place labels change with the wall shape and the MuJoCo version.

## Later

Liquid, powder, pipetting, uncapping, and a trained policy.
