"""Jaw midpoint and inverse kinematics for the SO-101 gripper."""

from __future__ import annotations

import mujoco
import numpy as np

ARM_JOINTS = 5
OPEN_GRIPPER = 0.25
CLOSED_GRIPPER = 0.12


class JawKinematics:
    """Jaw midpoint from the two fingertip pads."""

    def __init__(self, model: mujoco.MjModel):
        self.model = model
        self.fixed_pad = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "fixed_pad")
        self.moving_pad = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "moving_pad")
        if self.fixed_pad < 0 or self.moving_pad < 0:
            raise RuntimeError("scene is missing gripper pad geoms")

    def midpoint(self, data: mujoco.MjData) -> np.ndarray:
        return 0.5 * (data.geom_xpos[self.fixed_pad] + data.geom_xpos[self.moving_pad])


def solve_jaw_pose(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    jaw: JawKinematics,
    target: np.ndarray,
    seed: np.ndarray,
    gripper: float = OPEN_GRIPPER,
    iters: int = 120,
) -> np.ndarray:
    """Move the jaw midpoint to target. Returns a 6-vector of joint angles."""
    q = np.array(seed, dtype=float)
    q[5] = gripper
    vial_qpos = data.qpos[6:].copy()

    for _ in range(iters):
        mid = _mid_at(model, data, jaw, q, vial_qpos)
        err = target - mid
        if np.linalg.norm(err) < 0.001:
            break
        jac = np.zeros((3, ARM_JOINTS))
        eps = 1e-4
        for j in range(ARM_JOINTS):
            qp = q.copy()
            qp[j] += eps
            jac[:, j] = (_mid_at(model, data, jaw, qp, vial_qpos) - mid) / eps
        step = jac.T @ np.linalg.solve(jac @ jac.T + 1e-3 * np.eye(3), err)
        q[:ARM_JOINTS] += np.clip(step, -0.12, 0.12)
        for j in range(ARM_JOINTS):
            lo, hi = model.jnt_range[j]
            q[j] = float(np.clip(q[j], lo + 0.02, hi - 0.02))

    mid = _mid_at(model, data, jaw, q, vial_qpos)
    if np.linalg.norm(target - mid) > 0.004:
        raise RuntimeError(f"IK missed target {target} by {np.linalg.norm(target - mid):.4f} m")
    data.qpos[6:] = vial_qpos
    return q


def _mid_at(model, data, jaw, q, vial_qpos) -> np.ndarray:
    data.qpos[:6] = q
    data.qpos[6:] = vial_qpos
    mujoco.mj_forward(model, data)
    return jaw.midpoint(data)
