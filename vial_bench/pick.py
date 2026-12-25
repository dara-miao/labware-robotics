"""Scripted pick from the rack and place into the holder."""

from __future__ import annotations

from dataclasses import dataclass

import mujoco
import numpy as np

from vial_bench import grasp
from vial_bench.grasp import JawKinematics, solve_jaw_pose

RACK_XY = np.array([0.22, 0.055])
HOLDER_XY = np.array([0.22, -0.055])
GRASP_Z = 0.028
ABOVE_Z = 0.080
PLACE_Z = 0.030

# Seeds from a pose search. The rest pose is a poor start for the rack and holder.
RACK_ABOVE_SEED = np.array([-0.3486, -0.2476, 0.2776, 1.4038, -1.3598, grasp.OPEN_GRIPPER])
HOLDER_ABOVE_SEED = np.array([0.3474, -0.2260, 0.1799, 1.4905, 1.5138, grasp.OPEN_GRIPPER])


@dataclass
class PickResult:
    seated: bool
    vial_pos: np.ndarray
    upright: float
    reason: str
    label: str = ""
    grasped: bool = False
    lifted: bool = False
    held_at_place: bool = False


def run_pick(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    grasp_offset: np.ndarray | None = None,
    place_offset: np.ndarray | None = None,
) -> PickResult:
    jaw = JawKinematics(model)
    _reset(model, data)
    _hold(model, data, 0.4)

    grasp_xy = RACK_XY + (np.zeros(2) if grasp_offset is None else np.asarray(grasp_offset, dtype=float))
    place_xy = HOLDER_XY + (np.zeros(2) if place_offset is None else np.asarray(place_offset, dtype=float))

    rack_open, rack_closed = _compensated_grasp(
        model, data, jaw, np.array([*grasp_xy, GRASP_Z]), RACK_ABOVE_SEED
    )
    rack_above = _above(model, data, jaw, rack_open, grasp.OPEN_GRIPPER)
    holder_open, holder_closed = _compensated_grasp(
        model, data, jaw, np.array([*place_xy, PLACE_Z]), HOLDER_ABOVE_SEED
    )
    holder_above = _above(model, data, jaw, holder_open, grasp.OPEN_GRIPPER)

    _move(model, data, rack_above, 1.0)
    _move(model, data, rack_open, 0.8)
    _move(model, data, rack_closed, 0.7)
    _hold(model, data, 0.2)
    grasped = _vial_touches_gripper(model, data)
    lift = rack_above.copy()
    lift[5] = grasp.CLOSED_GRIPPER
    _move(model, data, lift, 1.0)
    lifted = _vial_height(model, data) > 0.03
    carry = holder_above.copy()
    carry[5] = grasp.CLOSED_GRIPPER
    _move(model, data, carry, 1.0)
    # Record the carry before the place lowers the vial into the holder.
    held_at_place = _vial_touches_gripper(model, data) and _vial_height(model, data) > 0.03
    place = holder_closed.copy()
    _move(model, data, place, 0.9)
    _hold(model, data, 0.2)
    opened = holder_open.copy()
    _move(model, data, opened, 0.5)
    retreat = holder_above.copy()
    _move(model, data, retreat, 0.8)
    _hold(model, data, 0.6)
    result = score_seat(model, data)
    result.grasped = grasped
    result.lifted = lifted
    result.held_at_place = held_at_place
    result.label = label_attempt(result)
    return result


def score_seat(model: mujoco.MjModel, data: mujoco.MjData) -> PickResult:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pos = data.xpos[vial].copy()
    up = float(data.xmat[vial].reshape(3, 3)[2, 2])
    xy_err = float(np.linalg.norm(pos[:2] - HOLDER_XY))
    in_holder = xy_err < 0.004 and 0.001 < pos[2] < 0.010
    upright = up > 0.95
    touching_gripper = _vial_touches_gripper(model, data)
    if in_holder and upright and not touching_gripper:
        return PickResult(True, pos, up, "seated")
    if touching_gripper:
        reason = "still held"
    elif xy_err >= 0.004:
        reason = "not over the holder"
    elif not upright:
        reason = "tilted"
    else:
        reason = "not down in the holder"
    return PickResult(False, pos, up, reason)


def label_attempt(result: PickResult) -> str:
    if result.seated:
        return "seated"
    if not result.grasped:
        return "missed"
    if not result.lifted:
        return "slipped"
    if not result.held_at_place:
        return "dropped"
    if result.upright <= 0.95:
        return "tilted"
    xy_err = float(np.linalg.norm(result.vial_pos[:2] - HOLDER_XY))
    if xy_err < 0.012:
        return "rim"
    return "unseated"


def _vial_height(model: mujoco.MjModel, data: mujoco.MjData) -> float:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    return float(data.xpos[vial][2])


def _compensated_grasp(model, data, jaw, vial_xyz, seed):
    """Open pose whose closed pad midpoint lands on the vial."""
    open_guess = solve_jaw_pose(model, data, jaw, vial_xyz, seed, grasp.OPEN_GRIPPER)
    closed_guess = open_guess.copy()
    closed_guess[5] = grasp.CLOSED_GRIPPER
    delta = _mid_at(model, data, jaw, closed_guess) - _mid_at(model, data, jaw, open_guess)
    open_pose = solve_jaw_pose(model, data, jaw, vial_xyz - delta, open_guess, grasp.OPEN_GRIPPER)
    closed_pose = open_pose.copy()
    closed_pose[5] = grasp.CLOSED_GRIPPER
    return open_pose, closed_pose


def _above(model, data, jaw, open_pose, gripper):
    mid = _mid_at(model, data, jaw, open_pose)
    target = np.array([mid[0], mid[1], ABOVE_Z])
    return solve_jaw_pose(model, data, jaw, target, open_pose, gripper)


def _mid_at(model, data, jaw, q) -> np.ndarray:
    saved = data.qpos.copy()
    data.qpos[:6] = q
    mujoco.mj_forward(model, data)
    mid = jaw.midpoint(data).copy()
    data.qpos[:] = saved
    mujoco.mj_forward(model, data)
    return mid


def _reset(model: mujoco.MjModel, data: mujoco.MjData) -> None:
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.mj_forward(model, data)


def _move(model: mujoco.MjModel, data: mujoco.MjData, target: np.ndarray, duration: float) -> None:
    steps = max(1, int(duration / model.opt.timestep))
    start = data.ctrl.copy()
    for i in range(steps):
        alpha = (i + 1) / steps
        data.ctrl[:] = start + alpha * (target - start)
        mujoco.mj_step(model, data)


def _hold(model: mujoco.MjModel, data: mujoco.MjData, duration: float) -> None:
    steps = max(1, int(duration / model.opt.timestep))
    for _ in range(steps):
        mujoco.mj_step(model, data)


def _vial_touches_gripper(model: mujoco.MjModel, data: mujoco.MjData) -> bool:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pads = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "fixed_pad"),
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "moving_pad"),
    }
    for i in range(data.ncon):
        contact = data.contact[i]
        bodies = {
            model.geom_bodyid[contact.geom1],
            model.geom_bodyid[contact.geom2],
        }
        geoms = {contact.geom1, contact.geom2}
        if vial in bodies and geoms & pads:
            return True
    return False
