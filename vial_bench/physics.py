"""Contact and solver settings for the vial bench."""

from __future__ import annotations

from copy import deepcopy

import mujoco
import numpy as np

from vial_bench.checks import guard_pick

# Each setting is one contact or solver change. The default scene stays the baseline.
PHYSICS_SETTINGS = (
    {"name": "default"},
    {"name": "timestep_1ms", "timestep": 0.001},
    {"name": "timestep_0.5ms", "timestep": 0.0005},
    {"name": "stiff_contact", "solref": (0.008, 1.0)},
    {"name": "soft_contact", "solref": (0.04, 1.0)},
    {"name": "more_iterations", "iterations": 200},
    {"name": "elliptic_cone", "cone": "elliptic"},
    {"name": "noslip", "noslip_iterations": 10},
)


def snapshot(model: mujoco.MjModel) -> dict:
    return {
        "timestep": float(model.opt.timestep),
        "iterations": int(model.opt.iterations),
        "noslip_iterations": int(model.opt.noslip_iterations),
        "cone": int(model.opt.cone),
        "solref": model.geom_solref.copy(),
        "solimp": model.geom_solimp.copy(),
    }


def restore(model: mujoco.MjModel, saved: dict) -> None:
    model.opt.timestep = saved["timestep"]
    model.opt.iterations = saved["iterations"]
    model.opt.noslip_iterations = saved["noslip_iterations"]
    model.opt.cone = saved["cone"]
    model.geom_solref[:] = saved["solref"]
    model.geom_solimp[:] = saved["solimp"]


def apply_setting(model: mujoco.MjModel, setting: dict) -> None:
    if "timestep" in setting:
        model.opt.timestep = float(setting["timestep"])
    if "iterations" in setting:
        model.opt.iterations = int(setting["iterations"])
    if "noslip_iterations" in setting:
        model.opt.noslip_iterations = int(setting["noslip_iterations"])
    if setting.get("cone") == "elliptic":
        model.opt.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    if setting.get("cone") == "pyramidal":
        model.opt.cone = mujoco.mjtCone.mjCONE_PYRAMIDAL
    if "solref" in setting:
        model.geom_solref[:, 0] = float(setting["solref"][0])
        model.geom_solref[:, 1] = float(setting["solref"][1])


def tune_physics(model: mujoco.MjModel, place_offset=(0.0, 0.0)) -> list[dict]:
    """Run the same place under each contact and solver setting."""
    saved = snapshot(model)
    rows = []
    try:
        for setting in PHYSICS_SETTINGS:
            restore(model, saved)
            apply_setting(model, setting)
            guard = guard_pick(model, place_offset=np.array(place_offset, dtype=float))
            rows.append(
                {
                    "setting": setting["name"],
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "seated": guard["seated"],
                    "trustworthy": guard["trustworthy"],
                    "deepest_penetration_m": guard["deepest_penetration_m"],
                    "deepest_pair": guard["deepest_pair"],
                    "flags": guard["flags"],
                    "success": guard["success"],
                }
            )
    finally:
        restore(model, saved)
    return rows


def setting_names() -> list[str]:
    return [setting["name"] for setting in PHYSICS_SETTINGS]


def copy_settings() -> tuple[dict, ...]:
    return deepcopy(PHYSICS_SETTINGS)
