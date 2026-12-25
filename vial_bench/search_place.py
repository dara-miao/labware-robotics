"""Search a failed held place on a 2.5 mm grid before the gripper opens."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench import grasp
from vial_bench.grasp import JawKinematics
from vial_bench.pick import (
    GRASP_Z,
    HOLDER_ABOVE_SEED,
    PLACE_Z,
    RACK_ABOVE_SEED,
    _Control,
    _above,
    _body_xy,
    _compensated_grasp,
    _reset,
    _vial_height,
    _vial_touches_gripper,
    label_attempt,
    score_seat,
    stage_of,
    success_check,
)

SEARCH_SPACING_M = 0.0025
SEARCH_OFFSETS = (
    (0.001, 0.0),
    (0.0, 0.001),
    (0.002, 0.0),
    (0.0, 0.002),
    (0.003, 0.0),
    (0.0, 0.003),
    (0.006, 0.0),
    (0.0, 0.006),
)
INSERTED_HEIGHT_M = 0.010
INSERTED_XY_M = 0.004


def run_search_batch(model: mujoco.MjModel, place_offsets=SEARCH_OFFSETS) -> list[dict]:
    rows = []
    for offset in place_offsets:
        first = _guarded_search(model, np.array(offset, dtype=float), search=False)
        retried = _guarded_search(model, np.array(offset, dtype=float), search=True)
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "first_label": first["label"],
                "first_seated": first["seated"],
                "first_held_inserted": first["held_inserted"],
                "first_trustworthy": first["trustworthy"],
                "search_label": retried["label"],
                "search_seated": retried["seated"],
                "search_attempts": retried["search_attempts"],
                "trustworthy": retried["trustworthy"],
                "deepest_penetration_m": retried["deepest_penetration_m"],
                "peak_force_n": retried["peak_force_n"],
                "flags": retried["flags"],
            }
        )
    return rows


def search_offsets(spacing: float = SEARCH_SPACING_M, rings: int = 2) -> list[tuple[float, float]]:
    offsets = [(0.0, 0.0)]
    for ring in range(1, rings + 1):
        for ex in range(-ring, ring + 1):
            for ey in range(-ring, ring + 1):
                if max(abs(ex), abs(ey)) != ring:
                    continue
                offsets.append((ex * spacing, ey * spacing))
    return offsets


def held_inserted(model, data, holder_xy) -> bool:
    """True when the held vial is already down in the hole and upright."""
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pos = data.xpos[vial]
    up = float(data.xmat[vial].reshape(3, 3)[2, 2])
    xy_err = float(np.linalg.norm(pos[:2] - holder_xy))
    return bool(
        xy_err < INSERTED_XY_M
        and INSERTED_HEIGHT_M > float(pos[2]) > 0.001
        and up > 0.95
        and _vial_touches_gripper(model, data)
    )


def _guarded_search(model, place_offset, search: bool) -> dict:
    from vial_bench.checks import ContactAudit

    data = mujoco.MjData(model)
    audit = ContactAudit(model)
    original = mujoco.mj_step

    def step(step_model, step_data, *args, **kwargs):
        original(step_model, step_data, *args, **kwargs)
        audit(step_model, step_data)

    mujoco.mj_step = step
    try:
        result, held_ok, attempts = _pick_with_search(model, data, place_offset, search=search)
    finally:
        mujoco.mj_step = original

    reading = audit.snapshot(float(result.vial_pos[2]))
    return {
        "label": result.label,
        "seated": result.seated,
        "held_inserted": held_ok,
        "search_attempts": attempts,
        "trustworthy": reading["trustworthy"],
        "deepest_penetration_m": reading["deepest_penetration_m"],
        "peak_force_n": reading["peak_force_n"],
        "flags": reading["flags"],
        "stage": result.stage,
    }


def _pick_with_search(model, data, place_offset, search: bool):
    jaw = JawKinematics(model)
    _reset(model, data)
    control = _Control(model, data, 0.0, None)
    control.hold(0.4)

    rack_xy = _body_xy(model, data, "rack")
    holder_xy = _body_xy(model, data, "holder")
    place_xy = holder_xy + np.asarray(place_offset, dtype=float)

    rack_open, rack_closed = _compensated_grasp(
        model, data, jaw, np.array([*rack_xy, GRASP_Z]), RACK_ABOVE_SEED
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
    held_at_place = _vial_touches_gripper(model, data) and _vial_height(model, data) > 0.03
    control.move(holder_closed, 0.9)
    control.hold(0.2)

    attempts = 1
    inserted = held_inserted(model, data, holder_xy)
    if search and held_at_place and not inserted and _vial_touches_gripper(model, data):
        inserted, extra = _search_while_held(model, data, control, jaw, holder_xy)
        attempts += extra

    opened = holder_open.copy()
    control.move(opened, 0.5)
    control.move(holder_above, 0.8)
    control.hold(0.6)
    result = score_seat(model, data, holder_xy=holder_xy)
    result.grasped = grasped
    result.lifted = lifted
    result.held_at_place = held_at_place
    result.label = label_attempt(result)
    result.stage = stage_of(result)
    result.success = success_check(result)
    return result, inserted, attempts


def _search_while_held(model, data, control, jaw, holder_xy):
    """Slide the held vial across a 2.5 mm grid at the place height."""
    attempts = 0
    for dx, dy in search_offsets():
        target = holder_xy + np.array([dx, dy])
        try:
            _open_pose, closed_pose = _compensated_grasp(
                model, data, jaw, np.array([*target, PLACE_Z]), data.qpos[:6]
            )
        except RuntimeError:
            break
        closed_pose[5] = grasp.CLOSED_GRIPPER
        control.move(closed_pose, 0.4)
        control.hold(0.1)
        attempts += 1
        if held_inserted(model, data, holder_xy):
            return True, attempts
        if not _vial_touches_gripper(model, data):
            return False, attempts
    return held_inserted(model, data, holder_xy), attempts
