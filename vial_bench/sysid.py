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
    """Compare vial friction against a recorded lift. Height does not separate every value."""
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
    matching = [row["vial_friction"] for row in trials if row["height_error_m"] < 1e-6]
    contact = identify_contact_timeconst(model)
    return {
        "recorded_label": recorded["label"],
        "recorded_source": recorded.get("source", "unknown"),
        "trials": trials,
        "matching_frictions": matching,
        "scene_friction": base,
        "friction_identified": len(matching) == 1,
        "contact": contact,
    }


def identify_contact_timeconst(model: mujoco.MjModel) -> dict:
    """Drop the vial into the holder and fit the contact time constant to that trace."""
    saved = model.geom_solref.copy()
    recorded = record_drop(model)
    target = np.asarray(recorded["vial_height_m"], dtype=float)
    trials = []
    try:
        for timeconst in (0.008, 0.02, 0.04):
            model.geom_solref[:, 0] = timeconst
            replay = record_drop(model)
            height = np.asarray(replay["vial_height_m"], dtype=float)
            length = min(len(target), len(height))
            error = float(np.mean(np.abs(target[:length] - height[:length])))
            trials.append({"solref_timeconst": timeconst, "height_error_m": error})
    finally:
        model.geom_solref[:] = saved
    best = min(trials, key=lambda row: row["height_error_m"])
    return {
        "scene_timeconst": float(saved[0, 0]),
        "best_timeconst": best["solref_timeconst"],
        "best_error_m": best["height_error_m"],
        "trials": trials,
    }


def record_drop(model: mujoco.MjModel) -> dict:
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "vial_free")
    qadr = model.jnt_qposadr[joint]
    data.qpos[qadr : qadr + 7] = [0.22, -0.055, 0.040, 1, 0, 0, 0]
    data.qvel[:] = 0
    mujoco.mj_forward(model, data)
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    heights = []
    steps = int(0.8 / model.opt.timestep)
    for _ in range(steps):
        mujoco.mj_step(model, data)
        heights.append(float(data.xpos[vial][2]))
    return {"vial_height_m": heights, "source": "simulation"}


def _vial_friction(model) -> float:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vial_body")
    return float(model.geom_friction[geom][0])


def _set_vial_friction(model, friction: float) -> None:
    for name in ("vial_body", "vial_cap"):
        geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        model.geom_friction[geom][0] = friction
