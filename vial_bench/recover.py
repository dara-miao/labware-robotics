"""Retry a failed place with one regrasp and a centered seat."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick

RECOVERY_OFFSETS = (
    (0.003, 0.0),
    (0.0, 0.003),
    (0.006, 0.0),
)


def run_recovery(model: mujoco.MjModel, place_offsets=RECOVERY_OFFSETS) -> list[dict]:
    rows = []
    for offset in place_offsets:
        first = guard_pick(model, place_offset=np.array(offset, dtype=float), recover=False)
        retried = guard_pick(model, place_offset=np.array(offset, dtype=float), recover=True)
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "first_label": first["label"],
                "first_stage": first["stage"],
                "recovered_label": retried["label"],
                "recovered_stage": retried["stage"],
                "recovered_seated": retried["seated"],
                "trustworthy": retried["trustworthy"],
                "flags": retried["flags"],
            }
        )
    return rows
