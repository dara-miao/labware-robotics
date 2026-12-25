"""Run a batch of pick-and-place attempts and count how each one ended."""

from __future__ import annotations

from collections import Counter

import mujoco
import numpy as np

from vial_bench.pick import run_pick

# Place offsets in metres. The first attempt is the nominal pose.
DEFAULT_PLACE_OFFSETS = (
    (0.0, 0.0),
    (0.003, 0.0),
    (-0.003, 0.0),
    (0.0, 0.003),
    (0.0, -0.003),
    (0.006, 0.0),
    (0.0, 0.006),
)


def run_trials(model: mujoco.MjModel, place_offsets=DEFAULT_PLACE_OFFSETS) -> list[dict]:
    rows = []
    for offset in place_offsets:
        data = mujoco.MjData(model)
        result = run_pick(model, data, place_offset=np.array(offset, dtype=float))
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "label": result.label,
                "reason": result.reason,
                "vial_pos": result.vial_pos.tolist(),
                "upright": result.upright,
            }
        )
    return rows


def summarize(rows: list[dict]) -> Counter:
    return Counter(row["label"] for row in rows)
