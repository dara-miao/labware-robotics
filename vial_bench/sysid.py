"""Fit a contact number by replaying a recorded motion."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick
from vial_bench.pick import run_pick

FRICTION_GRID = (0.3, 0.45, 0.6, 0.75, 0.9)


def record_motion(model: mujoco.MjModel) -> dict:
    """Record vial height during the nominal pick. The same log can hold a real trace later."""
    data = mujoco.MjData(model)
    heights = []
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")

    def on_step(step_model, step_data):
        heights.append(float(step_data.xpos[vial][2]))

    result = run_pick(model, data, on_step=on_step)
    return {
        "label": result.label,
        "stage": result.stage,
        "vial_height_m": heights,
        "source": "simulation",
    }


def identify_vial_friction(model: mujoco.MjModel, recorded: dict | None = None) -> dict:
    """Search vial friction for the replay whose lift height is closest to the recording."""
    recorded = record_motion(model) if recorded is None else recorded
    target = np.asarray(recorded["vial_height_m"], dtype=float)
    base = _vial_friction(model)
    trials = []
    try:
        for friction in FRICTION_GRID:
            _set_vial_friction(model, friction)
            replay = record_motion(model)
            height = np.asarray(replay["vial_height_m"], dtype=float)
            length = min(len(target), len(height))
            error = float(np.mean(np.abs(target[:length] - height[:length])))
            guard = guard_pick(model)
            trials.append(
                {
                    "vial_friction": friction,
                    "height_error_m": error,
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "seated": guard["seated"],
                }
            )
    finally:
        _set_vial_friction(model, base)
    best = min(trials, key=lambda row: row["height_error_m"])
    return {
        "recorded_label": recorded["label"],
        "recorded_source": recorded.get("source", "unknown"),
        "trials": trials,
        "best_friction": best["vial_friction"],
        "best_error_m": best["height_error_m"],
        "scene_friction": base,
    }


def _vial_friction(model) -> float:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vial_body")
    return float(model.geom_friction[geom][0])


def _set_vial_friction(model, friction: float) -> None:
    for name in ("vial_body", "vial_cap"):
        geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        model.geom_friction[geom][0] = friction
