"""Domain randomization for mass, friction, damping, delay, pose, camera, and light."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.checks import guard_pick

# Ranges stay inside the region the earlier sweep still seated, plus a small pose shift.
DEFAULT_RANGES = {
    "mass_kg": (0.010, 0.014),
    "vial_friction": (0.45, 0.80),
    "pad_friction": (1.0, 1.4),
    "damping_scale": (0.85, 1.15),
    "actuator_delay_s": (0.0, 0.012),
    "rack_shift_m": 0.002,
    "camera_shift_m": 0.015,
    "light_scale": (0.75, 1.20),
}


def snapshot_random(model: mujoco.MjModel) -> dict:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    return {
        "mass": float(model.body_mass[vial]),
        "inertia": model.body_inertia[vial].copy(),
        "vial_friction": _friction(model, "vial_body"),
        "cap_friction": _friction(model, "vial_cap"),
        "pad_friction": _friction(model, "fixed_pad"),
        "damping": model.dof_damping.copy(),
        "rack_pos": model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rack")].copy(),
        "holder_pos": model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")].copy(),
        "cam_pos": model.cam_pos.copy(),
        "light_diffuse": model.light_diffuse.copy(),
    }


def restore_random(model: mujoco.MjModel, saved: dict) -> None:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    model.body_mass[vial] = saved["mass"]
    model.body_inertia[vial] = saved["inertia"]
    _set_friction(model, "vial_body", saved["vial_friction"])
    _set_friction(model, "vial_cap", saved["cap_friction"])
    _set_friction(model, "fixed_pad", saved["pad_friction"])
    _set_friction(model, "moving_pad", saved["pad_friction"])
    model.dof_damping[:] = saved["damping"]
    model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rack")] = saved["rack_pos"]
    model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")] = saved["holder_pos"]
    model.cam_pos[:] = saved["cam_pos"]
    model.light_diffuse[:] = saved["light_diffuse"]


def apply_randomization(model: mujoco.MjModel, rng: np.random.Generator, ranges: dict | None = None) -> dict:
    ranges = DEFAULT_RANGES if ranges is None else ranges
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    mass = float(rng.uniform(*ranges["mass_kg"]))
    scale = mass / float(model.body_mass[vial])
    model.body_mass[vial] = mass
    model.body_inertia[vial] *= scale
    vial_friction = float(rng.uniform(*ranges["vial_friction"]))
    pad_friction = float(rng.uniform(*ranges["pad_friction"]))
    _set_friction(model, "vial_body", vial_friction)
    _set_friction(model, "vial_cap", min(0.95, vial_friction + 0.1))
    _set_friction(model, "fixed_pad", pad_friction)
    _set_friction(model, "moving_pad", pad_friction)
    damping_scale = float(rng.uniform(*ranges["damping_scale"]))
    model.dof_damping[:] *= damping_scale
    delay = float(rng.uniform(*ranges["actuator_delay_s"]))
    shift = float(ranges["rack_shift_m"])
    rack_delta = rng.uniform(-shift, shift, size=2)
    holder_delta = rng.uniform(-shift, shift, size=2)
    rack = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rack")
    holder = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")
    model.body_pos[rack][:2] += rack_delta
    model.body_pos[holder][:2] += holder_delta
    camera_shift = float(ranges["camera_shift_m"])
    model.cam_pos[:] += rng.uniform(-camera_shift, camera_shift, size=model.cam_pos.shape)
    light_scale = float(rng.uniform(*ranges["light_scale"]))
    model.light_diffuse[:] = np.clip(model.light_diffuse * light_scale, 0.0, 1.0)
    return {
        "mass_kg": mass,
        "vial_friction": vial_friction,
        "pad_friction": pad_friction,
        "damping_scale": damping_scale,
        "actuator_delay_s": delay,
        "rack_delta_m": rack_delta.tolist(),
        "holder_delta_m": holder_delta.tolist(),
        "light_scale": light_scale,
    }


def run_randomized(model: mujoco.MjModel, episodes: int = 8, seed: int = 7) -> list[dict]:
    saved = snapshot_random(model)
    rng = np.random.default_rng(seed)
    rows = []
    try:
        for episode in range(episodes):
            restore_random(model, saved)
            draw = apply_randomization(model, rng)
            guard = guard_pick(model, actuator_delay_s=draw["actuator_delay_s"], rng=rng)
            rows.append(
                {
                    "episode": episode,
                    "draw": draw,
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "seated": guard["seated"],
                    "trustworthy": guard["trustworthy"],
                    "deepest_penetration_m": guard["deepest_penetration_m"],
                    "flags": guard["flags"],
                    "success": guard["success"],
                }
            )
    finally:
        restore_random(model, saved)
    return rows


def _friction(model, name: str) -> float:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
    return float(model.geom_friction[geom][0])


def _set_friction(model, name: str, value: float) -> None:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
    model.geom_friction[geom][0] = value
