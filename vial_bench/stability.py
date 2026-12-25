"""Repeat the place batch under more than one timestep and solver setting."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick
from vial_bench.physics import apply_setting, restore, snapshot
from vial_bench.trials import DEFAULT_PLACE_OFFSETS

STABILITY_SETTINGS = (
    {"name": "default"},
    {"name": "timestep_1ms", "timestep": 0.001},
    {"name": "timestep_0.5ms", "timestep": 0.0005},
    {"name": "more_iterations", "iterations": 200},
)


def run_stability(model: mujoco.MjModel, place_offsets=DEFAULT_PLACE_OFFSETS) -> dict:
    saved = snapshot(model)
    by_setting = {}
    try:
        for setting in STABILITY_SETTINGS:
            restore(model, saved)
            apply_setting(model, setting)
            rows = []
            for offset in place_offsets:
                guard = guard_pick(model, place_offset=np.array(offset, dtype=float))
                rows.append(
                    {
                        "place_offset": tuple(float(v) for v in offset),
                        "label": guard["label"],
                        "stage": guard["stage"],
                        "trustworthy": guard["trustworthy"],
                        "deepest_penetration_m": guard["deepest_penetration_m"],
                        "flags": guard["flags"],
                    }
                )
            by_setting[setting["name"]] = rows
    finally:
        restore(model, saved)

    baseline = [row["label"] for row in by_setting["default"]]
    comparisons = []
    for offset_index, offset in enumerate(place_offsets):
        labels = {name: rows[offset_index]["label"] for name, rows in by_setting.items()}
        stable = len(set(labels.values())) == 1
        comparisons.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "labels": labels,
                "stable": stable,
                "baseline": baseline[offset_index],
            }
        )
    return {
        "by_setting": by_setting,
        "comparisons": comparisons,
        "stable_count": sum(1 for row in comparisons if row["stable"]),
        "unstable_count": sum(1 for row in comparisons if not row["stable"]),
    }
