"""Matched repeats, a noise floor, and a negative control for the place batch."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick
from vial_bench.trials import DEFAULT_PLACE_OFFSETS

NOISE_FLOOR_M = 1e-6
NEGATIVE_GEOM = "bottle_body"


def run_repeats(model: mujoco.MjModel, place_offsets=DEFAULT_PLACE_OFFSETS) -> dict:
    """Run the same place batch twice and count labels that change."""
    first = _batch(model, place_offsets)
    second = _batch(model, place_offsets)
    return _compare("repeat", first, second)


def run_noise_floor(
    model: mujoco.MjModel,
    place_offsets=DEFAULT_PLACE_OFFSETS,
    nudge_m: float = NOISE_FLOOR_M,
) -> dict:
    """Nudge the vial start by a tiny amount and compare labels with the baseline."""
    baseline = _batch(model, place_offsets)
    nudged = _batch(model, place_offsets, start_nudge_m=nudge_m)
    result = _compare("noise_floor", baseline, nudged)
    result["nudge_m"] = nudge_m
    return result


def run_negative_control(model: mujoco.MjModel, place_offsets=DEFAULT_PLACE_OFFSETS) -> dict:
    """Change a drawn bottle that does not collide, then repeat the place batch."""
    baseline = _batch(model, place_offsets)
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, NEGATIVE_GEOM)
    saved = model.geom_rgba[geom_id].copy()
    try:
        model.geom_rgba[geom_id] = [1.0, 0.0, 0.0, 1.0]
        changed = _batch(model, place_offsets)
    finally:
        model.geom_rgba[geom_id] = saved
    result = _compare("negative_control", baseline, changed)
    result["geom"] = NEGATIVE_GEOM
    result["collides"] = bool(model.geom_contype[geom_id] or model.geom_conaffinity[geom_id])
    return result


def _batch(model, place_offsets, start_nudge_m: float = 0.0) -> list[dict]:
    rows = []
    for offset in place_offsets:
        guard = guard_pick(
            model,
            place_offset=np.array(offset, dtype=float),
            start_nudge_m=start_nudge_m,
        )
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "label": guard["label"],
                "stage": guard["stage"],
                "seated": guard["seated"],
                "trustworthy": guard["trustworthy"],
                "deepest_penetration_m": guard["deepest_penetration_m"],
                "peak_force_n": guard["peak_force_n"],
                "energy_gain": guard["energy_gain"],
                "flags": guard["flags"],
            }
        )
    return rows


def _compare(name: str, first: list[dict], second: list[dict]) -> dict:
    changed = []
    for left, right in zip(first, second):
        if left["label"] != right["label"]:
            changed.append(
                {
                    "place_offset": left["place_offset"],
                    "before": left["label"],
                    "after": right["label"],
                }
            )
    return {
        "name": name,
        "baseline": first,
        "changed_count": len(changed),
        "changed": changed,
        "labels_before": [row["label"] for row in first],
        "labels_after": [row["label"] for row in second],
    }
