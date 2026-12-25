"""Run a batch of pick-and-place attempts and count how each one ended."""

from __future__ import annotations

from collections import Counter

import mujoco
import numpy as np

from vial_bench.checks import guard_pick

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
        guard = guard_pick(model, place_offset=np.array(offset, dtype=float))
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "label": guard["label"],
                "reason": guard["reason"],
                "vial_pos": guard["vial_pos"].tolist(),
                "upright": guard["upright"],
                "deepest_penetration_m": guard["deepest_penetration_m"],
                "deepest_pair": guard["deepest_pair"],
                "flags": guard["flags"],
            }
        )
    return rows


def summarize(rows: list[dict]) -> Counter:
    return Counter(row["label"] for row in rows)
