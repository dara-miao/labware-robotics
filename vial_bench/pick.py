"""Scripted pick from the rack and place into the holder."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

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
    stage: str = ""
    holder_xy: np.ndarray = field(default_factory=lambda: HOLDER_XY.copy())
    recovered: bool = False
    success: dict = field(default_factory=dict)


def run_pick(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    grasp_offset: np.ndarray | None = None,
    place_offset: np.ndarray | None = None,
    rack_xy: np.ndarray | None = None,
    holder_xy: np.ndarray | None = None,
    actuator_delay_s: float = 0.0,
    on_step=None,
    recover: bool = False,
    pose_noise_m: float = 0.0,
    rng: np.random.Generator | None = None,
    start_nudge_m: float = 0.0,
) -> PickResult:
    jaw = JawKinematics(model)
    _reset(model, data, start_nudge_m=start_nudge_m)
    control = _Control(model, data, actuator_delay_s, on_step)
    control.hold(0.4)

    rack_xy = _body_xy(model, data, "rack") if rack_xy is None else np.asarray(rack_xy, dtype=float)
    holder_xy = _body_xy(model, data, "holder") if holder_xy is None else np.asarray(holder_xy, dtype=float)
    observed_rack = _noisy_xy(rack_xy, pose_noise_m, rng)
    observed_holder = _noisy_xy(holder_xy, pose_noise_m, rng)

    grasp_xy = observed_rack + (np.zeros(2) if grasp_offset is None else np.asarray(grasp_offset, dtype=float))
    place_xy = observed_holder + (np.zeros(2) if place_offset is None else np.asarray(place_offset, dtype=float))

    rack_open, rack_closed = _compensated_grasp(
        model, data, jaw, np.array([*grasp_xy, GRASP_Z]), RACK_ABOVE_SEED
    )
    rack_above = _above(model, data, jaw, rack_open, grasp.OPEN_GRIPPER)
    holder_open, holder_closed = _compensated_grasp(
        model, data, jaw, np.array([*place_xy, PLACE_Z]), HOLDER_ABOVE_SEED
    )
    holder_above = _above(model, data, jaw, holder_open, grasp.OPEN_GRIPPER)

    control.move(rack_above, 1.0)
    control.move(rack_open, 0.8)
    control.move(rack_closed, 0.7)
    control.hold(0.2)
    grasped = _vial_touches_gripper(model, data)
    lift = rack_above.copy()
    lift[5] = grasp.CLOSED_GRIPPER
    control.move(lift, 1.0)
    lifted = _vial_height(model, data) > 0.03
    carry = holder_above.copy()
    carry[5] = grasp.CLOSED_GRIPPER
    control.move(carry, 1.0)
    # Record the carry before the place lowers the vial into the holder.
    held_at_place = _vial_touches_gripper(model, data) and _vial_height(model, data) > 0.03
    place = holder_closed.copy()
    control.move(place, 0.9)
    control.hold(0.2)
    opened = holder_open.copy()
    control.move(opened, 0.5)
    retreat = holder_above.copy()
    control.move(retreat, 0.8)
    control.hold(0.6)
    result = score_seat(model, data, holder_xy=holder_xy)
    result.grasped = grasped
    result.lifted = lifted
    result.held_at_place = held_at_place
    result.label = label_attempt(result)
    result.stage = stage_of(result)
    result.success = success_check(result)
    if recover and not result.seated:
        recovered = recover_place(model, data, holder_xy=holder_xy, on_step=on_step, actuator_delay_s=actuator_delay_s)
        recovered.grasped = result.grasped or recovered.grasped
        recovered.lifted = result.lifted or recovered.lifted
        recovered.held_at_place = recovered.held_at_place
        recovered.recovered = True
        recovered.label = label_attempt(recovered)
        recovered.stage = "recover" if not recovered.seated else "done"
        recovered.success = success_check(recovered)
        return recovered
    return result


def recover_place(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    holder_xy: np.ndarray | None = None,
    on_step=None,
    actuator_delay_s: float = 0.0,
) -> PickResult:
    """Regrasp a free vial and try the centered place once."""
    jaw = JawKinematics(model)
    control = _Control(model, data, actuator_delay_s, on_step)
    holder_xy = _body_xy(model, data, "holder") if holder_xy is None else np.asarray(holder_xy, dtype=float)
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    vial_xy = data.xpos[vial][:2].copy()
    upright = float(data.xmat[vial].reshape(3, 3)[2, 2])
    seed = data.qpos[:6].copy()
    seed[5] = grasp.OPEN_GRIPPER

    if upright < 0.95:
        result = score_seat(model, data, holder_xy=holder_xy)
        result.grasped = False
        result.lifted = False
        result.held_at_place = False
        result.reason = "tilted"
        return result

    grasp_z = max(GRASP_Z, float(data.xpos[vial][2]) + 0.023)
    try:
        open_pose, closed_pose = _compensated_grasp(
            model, data, jaw, np.array([vial_xy[0], vial_xy[1], grasp_z]), seed
        )
        above = _above(model, data, jaw, open_pose, grasp.OPEN_GRIPPER)
        holder_open, holder_closed = _compensated_grasp(
            model, data, jaw, np.array([*holder_xy, PLACE_Z]), HOLDER_ABOVE_SEED
        )
        holder_above = _above(model, data, jaw, holder_open, grasp.OPEN_GRIPPER)
    except RuntimeError:
        result = score_seat(model, data, holder_xy=holder_xy)
        result.grasped = False
        return result

    control.move(above, 0.8)
    control.move(open_pose, 0.7)
    control.move(closed_pose, 0.6)
    control.hold(0.2)
    grasped = _vial_touches_gripper(model, data)
    lift = above.copy()
    lift[5] = grasp.CLOSED_GRIPPER
    control.move(lift, 0.8)
    lifted = _vial_height(model, data) > 0.03
    carry = holder_above.copy()
    carry[5] = grasp.CLOSED_GRIPPER
    control.move(carry, 0.9)
    held = _vial_touches_gripper(model, data) and _vial_height(model, data) > 0.03
    control.move(holder_closed, 0.8)
    control.hold(0.2)
    control.move(holder_open, 0.5)
    control.move(holder_above, 0.7)
    control.hold(0.5)
    result = score_seat(model, data, holder_xy=holder_xy)
    result.grasped = grasped
    result.lifted = lifted
    result.held_at_place = held
    return result


def score_seat(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    holder_xy: np.ndarray | None = None,
) -> PickResult:
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pos = data.xpos[vial].copy()
    up = float(data.xmat[vial].reshape(3, 3)[2, 2])
    holder_xy = _body_xy(model, data, "holder") if holder_xy is None else np.asarray(holder_xy, dtype=float)
    xy_err = float(np.linalg.norm(pos[:2] - holder_xy))
    in_holder = xy_err < 0.004 and 0.001 < pos[2] < 0.010
    upright = up > 0.95
    touching_gripper = _vial_touches_gripper(model, data)
    if in_holder and upright and not touching_gripper:
        result = PickResult(True, pos, up, "seated", holder_xy=holder_xy.copy())
        result.success = success_check(result, in_holder=True, released=True)
        return result
    if touching_gripper:
        reason = "still held"
    elif xy_err >= 0.004:
        reason = "not over the holder"
    elif not upright:
        reason = "tilted"
    else:
        reason = "not down in the holder"
    result = PickResult(False, pos, up, reason, holder_xy=holder_xy.copy())
    result.success = success_check(result, in_holder=in_holder, released=not touching_gripper)
    return result


def success_check(result: PickResult, in_holder: bool | None = None, released: bool | None = None) -> dict:
    """The same three-part seat check used in simulation and on the real arm."""
    xy_err = float(np.linalg.norm(result.vial_pos[:2] - result.holder_xy))
    if in_holder is None:
        in_holder = xy_err < 0.004 and 0.001 < float(result.vial_pos[2]) < 0.010
    upright = result.upright > 0.95
    if released is None:
        released = result.reason != "still held"
    return {
        "in_hole": bool(in_holder),
        "upright": bool(upright),
        "released": bool(released),
        "seated": bool(in_holder and upright and released),
        "xy_error_m": xy_err,
        "height_m": float(result.vial_pos[2]),
        "upright_score": float(result.upright),
    }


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
    xy_err = float(np.linalg.norm(result.vial_pos[:2] - result.holder_xy))
    if xy_err < 0.012:
        return "rim"
    return "unseated"


def stage_of(result: PickResult) -> str:
    if result.seated:
        return "done"
    if not result.grasped:
        return "grasp"
    if not result.lifted:
        return "lift"
    if not result.held_at_place:
        return "carry"
    if result.reason == "still held":
        return "release"
    return "place"


def body_xy(model: mujoco.MjModel, data: mujoco.MjData, name: str) -> np.ndarray:
    return _body_xy(model, data, name)


def _body_xy(model: mujoco.MjModel, data: mujoco.MjData, name: str) -> np.ndarray:
    body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
    return data.xpos[body][:2].copy()


def _noisy_xy(xy: np.ndarray, noise_m: float, rng: np.random.Generator | None) -> np.ndarray:
    if noise_m <= 0:
        return np.asarray(xy, dtype=float)
    rng = np.random.default_rng(0) if rng is None else rng
    return np.asarray(xy, dtype=float) + rng.uniform(-noise_m, noise_m, size=2)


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


def _reset(model: mujoco.MjModel, data: mujoco.MjData, start_nudge_m: float = 0.0) -> None:
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.mj_forward(model, data)
    rack = _body_xy(model, data, "rack")
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "vial_free")
    qadr = model.jnt_qposadr[joint]
    data.qpos[qadr : qadr + 3] = [rack[0] + float(start_nudge_m), rack[1], 0.005]
    data.qpos[qadr + 3 : qadr + 7] = [1, 0, 0, 0]
    data.qvel[:] = 0
    mujoco.mj_forward(model, data)


class _Control:
    """Apply joint targets, optionally after an actuator delay."""

    def __init__(self, model, data, delay_s: float, on_step):
        self.model = model
        self.data = data
        self.on_step = on_step
        self.delay_steps = max(0, int(round(delay_s / model.opt.timestep)))
        self.queue: deque[np.ndarray] = deque()

    def move(self, target: np.ndarray, duration: float) -> None:
        steps = max(1, int(duration / self.model.opt.timestep))
        start = self.data.ctrl.copy()
        for i in range(steps):
            alpha = (i + 1) / steps
            self._command(start + alpha * (target - start))
            self._step()

    def hold(self, duration: float) -> None:
        steps = max(1, int(duration / self.model.opt.timestep))
        held = self.data.ctrl.copy()
        for _ in range(steps):
            self._command(held)
            self._step()

    def _command(self, target: np.ndarray) -> None:
        if self.delay_steps <= 0:
            self.data.ctrl[:] = target
            return
        self.queue.append(np.array(target, dtype=float))
        if len(self.queue) > self.delay_steps:
            self.data.ctrl[:] = self.queue.popleft()

    def _step(self) -> None:
        mujoco.mj_step(self.model, self.data)
        if self.on_step is not None:
            self.on_step(self.model, self.data)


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
