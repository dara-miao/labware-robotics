"""Privileged simulation signals and the noisier signals a real sensor would give."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench.pick import score_seat, success_check


def privileged_observation(model: mujoco.MjModel, data: mujoco.MjData) -> dict:
    """Exact pose, contacts, and forces. Available in simulation only."""
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    holder = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")
    force = 0.0
    deepest = 0.0
    for index in range(data.ncon):
        contact = data.contact[index]
        deepest = min(deepest, float(contact.dist))
        wrench = np.zeros(6)
        mujoco.mj_contactForce(model, data, index, wrench)
        force = max(force, float(np.linalg.norm(wrench[:3])))
    scored = score_seat(model, data)
    return {
        "mode": "privileged",
        "vial_pos": data.xpos[vial].tolist(),
        "holder_pos": data.xpos[holder].tolist(),
        "upright": float(data.xmat[vial].reshape(3, 3)[2, 2]),
        "joint_pos": data.qpos[:6].tolist(),
        "contact_force_n": force,
        "deepest_penetration_m": deepest,
        "success": scored.success,
    }


def sensor_observation(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    pose_noise_m: float = 0.003,
    rng: np.random.Generator | None = None,
) -> dict:
    """Joint positions and a noisy vial pose. No contact force."""
    rng = np.random.default_rng(0) if rng is None else rng
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    noisy = data.xpos[vial].copy()
    noisy[:2] += rng.uniform(-pose_noise_m, pose_noise_m, size=2)
    holder = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")
    holder_xy = data.xpos[holder][:2]
    upright = float(data.xmat[vial].reshape(3, 3)[2, 2])
    xy_err = float(np.linalg.norm(noisy[:2] - holder_xy))
    in_holder = xy_err < 0.004 and 0.001 < float(noisy[2]) < 0.010
    fake = score_seat(model, data)
    fake.vial_pos = noisy
    fake.upright = upright
    fake.holder_xy = holder_xy.copy()
    success = success_check(fake, in_holder=in_holder, released=fake.success["released"])
    return {
        "mode": "sensor",
        "vial_pos": noisy.tolist(),
        "holder_pos": data.xpos[holder].tolist(),
        "upright": upright,
        "joint_pos": data.qpos[:6].tolist(),
        "pose_noise_m": pose_noise_m,
        "success": success,
    }


def compare_observations(model: mujoco.MjModel, data: mujoco.MjData, pose_noise_m: float = 0.003) -> dict:
    privileged = privileged_observation(model, data)
    sensor = sensor_observation(model, data, pose_noise_m=pose_noise_m)
    return {
        "privileged": privileged,
        "sensor": sensor,
        "success_agrees": privileged["success"]["seated"] == sensor["success"]["seated"],
    }
