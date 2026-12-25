"""Collision-shape checks and a contact guardrail for the vial pick."""

from __future__ import annotations

import math

import mujoco
import numpy as np

from vial_bench.pick import HOLDER_XY, RACK_XY, run_pick

VIAL_RADIUS = 0.0075
CAP_RADIUS = 0.0080
MAX_PENETRATION = 0.0015


def check_holder(model: mujoco.MjModel) -> dict:
    """Measure the holder opening and confirm the wall is closed around it."""
    return _check_opening(
        model,
        prefix="holder_wall",
        center=HOLDER_XY,
        z=0.014,
        expected_radius=0.00825,
    )


def check_rack(model: mujoco.MjModel) -> dict:
    """Measure the rack well and confirm the wall is closed around it."""
    return _check_opening(
        model,
        prefix="rack_wall",
        center=RACK_XY,
        z=0.008,
        expected_radius=0.0085,
    )


def guard_pick(
    model: mujoco.MjModel,
    grasp_offset: np.ndarray | None = None,
    place_offset: np.ndarray | None = None,
    actuator_delay_s: float = 0.0,
    recover: bool = False,
    pose_noise_m: float = 0.0,
    rng=None,
) -> dict:
    """Run one pick and flag contacts the arm should not produce."""
    data = mujoco.MjData(model)
    deepest = 0.0
    deepest_pair = ("", "")
    foreign = set()
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pads = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "fixed_pad"),
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "moving_pad"),
    }
    original = mujoco.mj_step

    def step(step_model, step_data, *args, **kwargs):
        nonlocal deepest, deepest_pair
        original(step_model, step_data, *args, **kwargs)
        for index in range(step_data.ncon):
            contact = step_data.contact[index]
            if contact.dist < deepest:
                deepest = float(contact.dist)
                deepest_pair = (
                    _geom_name(step_model, contact.geom1),
                    _geom_name(step_model, contact.geom2),
                )
            bodies = {
                step_model.geom_bodyid[contact.geom1],
                step_model.geom_bodyid[contact.geom2],
            }
            geoms = {contact.geom1, contact.geom2}
            if vial not in bodies:
                continue
            for geom_id in geoms:
                if geom_id in pads or step_model.geom_bodyid[geom_id] == vial:
                    continue
                name = _geom_name(step_model, geom_id)
                if name == "bench" or name.startswith(("rack_", "holder_")):
                    continue
                if step_model.geom_contype[geom_id] == 0:
                    continue
                foreign.add(name)

    mujoco.mj_step = step
    try:
        result = run_pick(
            model,
            data,
            grasp_offset=grasp_offset,
            place_offset=place_offset,
            actuator_delay_s=actuator_delay_s,
            recover=recover,
            pose_noise_m=pose_noise_m,
            rng=rng,
        )
    finally:
        mujoco.mj_step = original

    flags = []
    if deepest < -MAX_PENETRATION:
        flags.append("penetration")
    if foreign:
        flags.append("arm_contact")
    if result.vial_pos[2] < -0.001:
        flags.append("below_bench")
    return {
        "label": result.label,
        "seated": result.seated,
        "deepest_penetration_m": deepest,
        "deepest_pair": deepest_pair,
        "foreign_contacts": sorted(foreign),
        "flags": flags,
        "trustworthy": flags == [],
        "vial_pos": result.vial_pos,
        "upright": result.upright,
        "reason": result.reason,
        "stage": result.stage,
        "success": result.success,
        "grasped": result.grasped,
        "lifted": result.lifted,
        "held_at_place": result.held_at_place,
    }


def _check_opening(model, prefix, center, z, expected_radius) -> dict:
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    walls = _geoms_named(model, prefix)
    radii = [_first_wall_radius(model, data, walls, center, deg, z) for deg in range(360)]
    opening = min(radii)
    gaps = {
        round(opening + extra, 5): _wall_misses(model, data, walls, center, opening + extra, z)
        for extra in (0.001, 0.003, 0.005)
    }
    hole_clear = not any(
        _point_in_geom(model, data, geom_id, np.array([center[0], center[1], z]))
        for geom_id in walls
    )
    return {
        "opening_min_m": opening,
        "opening_max_m": max(radii),
        "expected_radius_m": expected_radius,
        "body_clearance_m": opening - VIAL_RADIUS,
        "cap_clearance_m": opening - CAP_RADIUS,
        "wall_gaps": gaps,
        "hole_clear": hole_clear,
        "body_fits": opening > VIAL_RADIUS,
        "cap_fits": opening > CAP_RADIUS,
        "wall_closed": all(count == 0 for count in gaps.values()),
    }


def _geoms_named(model, prefix: str) -> list[int]:
    found = []
    for geom_id in range(model.ngeom):
        if _geom_name(model, geom_id).startswith(prefix):
            found.append(geom_id)
    return found


def _geom_name(model, geom_id: int) -> str:
    return mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom_id) or f"geom{geom_id}"


def _first_wall_radius(model, data, walls, center, deg, z) -> float:
    angle = math.radians(deg)
    for radius in np.linspace(0.004, 0.016, 800):
        point = np.array([
            center[0] + radius * math.cos(angle),
            center[1] + radius * math.sin(angle),
            z,
        ])
        if any(_point_in_geom(model, data, geom_id, point) for geom_id in walls):
            return float(radius)
    return float("inf")


def _wall_misses(model, data, walls, center, radius, z) -> int:
    misses = 0
    for deg in range(360):
        angle = math.radians(deg)
        point = np.array([
            center[0] + radius * math.cos(angle),
            center[1] + radius * math.sin(angle),
            z,
        ])
        if not any(_point_in_geom(model, data, geom_id, point) for geom_id in walls):
            misses += 1
    return misses


def _point_in_geom(model, data, geom_id, point) -> bool:
    local = data.geom_xmat[geom_id].reshape(3, 3).T @ (point - data.geom_xpos[geom_id])
    size = model.geom_size[geom_id]
    if model.geom_type[geom_id] == mujoco.mjtGeom.mjGEOM_BOX:
        return bool(np.all(np.abs(local) <= size + 1e-6))
    if model.geom_type[geom_id] == mujoco.mjtGeom.mjGEOM_CYLINDER:
        radial = float(np.hypot(local[0], local[1]))
        return radial <= size[0] + 1e-6 and abs(local[2]) <= size[1] + 1e-6
    return False
