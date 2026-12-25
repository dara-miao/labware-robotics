"""Add pose noise to the grasp and place targets and record the labels."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick

POSE_NOISE_M = (0.0, 0.001, 0.002, 0.003, 0.005)


def run_pose_noise(model: mujoco.MjModel, seeds=(1, 2, 3)) -> list[dict]:
    rows = []
    for noise in POSE_NOISE_M:
        for seed in seeds:
            rng = np.random.default_rng(seed)
            guard = guard_pick(model, pose_noise_m=noise, rng=rng)
            rows.append(
                {
                    "pose_noise_m": noise,
                    "seed": seed,
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "seated": guard["seated"],
                    "trustworthy": guard["trustworthy"],
                    "deepest_penetration_m": guard["deepest_penetration_m"],
                    "flags": guard["flags"],
                    "success": guard["success"],
                }
            )
    return rows
