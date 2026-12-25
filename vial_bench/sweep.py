"""Vary assumed pick numbers and record whether the vial seats."""

from __future__ import annotations

import math

import mujoco
import numpy as np

from vial_bench import grasp
from vial_bench.checks import check_holder, guard_pick

GRASP_OFFSETS = (
    (0.0, 0.0),
    (0.0005, 0.0),
    (0.001, 0.0),
    (0.0, 0.001),
    (0.002, 0.0),
    (0.0, 0.002),
)
PLACE_OFFSETS = (
    (0.0, 0.0),
    (0.001, 0.0),
    (0.0, 0.001),
    (0.002, 0.0),
    (0.003, 0.0),
)
VIAL_FRICTIONS = (0.3, 0.6, 0.9)
CLOSED_GRIPPERS = (0.12, 0.115, 0.11)
HOLDER_HOLES = (0.0076, 0.0078, 0.0080, 0.00825, 0.0085, 0.0090)
VIAL_DIAMETERS = (0.0140, 0.0145, 0.0150, 0.0155, 0.0160)


def run_sweep(model: mujoco.MjModel) -> list[dict]:
    rows = []
    for offset in GRASP_OFFSETS:
        rows.append(_run(model, "grasp_offset", offset, grasp_offset=offset))
    for offset in PLACE_OFFSETS:
        rows.append(_run(model, "place_offset", offset, place_offset=offset))
    base_friction = _vial_friction(model)
    for friction in VIAL_FRICTIONS:
        _set_vial_friction(model, friction)
        rows.append(_run(model, "vial_friction", friction))
    _set_vial_friction(model, base_friction)
    base_close = grasp.CLOSED_GRIPPER
    for close in CLOSED_GRIPPERS:
        grasp.CLOSED_GRIPPER = close
        rows.append(_run(model, "closed_gripper", close))
    grasp.CLOSED_GRIPPER = base_close
    rows.extend(_geometry_rows())
    return rows


def _geometry_rows() -> list[dict]:
    rows = []
    for hole in HOLDER_HOLES:
        model = _fresh_model()
        _set_holder_hole(model, hole)
        opening = check_holder(model)
        row = _run(model, "holder_hole", hole)
        row["opening_min_m"] = opening["opening_min_m"]
        row["wall_closed"] = opening["wall_closed"]
        rows.append(row)
    for diameter in VIAL_DIAMETERS:
        model = _fresh_model()
        _set_vial_diameter(model, diameter)
        rows.append(_run(model, "vial_diameter", diameter))
    return rows


def _fresh_model() -> mujoco.MjModel:
    from pathlib import Path

    scene = Path(__file__).resolve().parents[1] / "models" / "scene.xml"
    return mujoco.MjModel.from_xml_path(str(scene))


def _set_holder_hole(model: mujoco.MjModel, hole_radius: float) -> None:
    """Move the holder wall so the opening matches hole_radius."""
    count = 16
    half_thick = 0.003
    center_r = hole_radius + half_thick
    outer_r = hole_radius + 2 * half_thick
    half_tan = outer_r * math.tan(math.pi / count) + 0.00025
    for index in range(count):
        geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"holder_wall_{index}")
        angle = 2 * math.pi * index / count
        model.geom_pos[geom] = [
            center_r * math.cos(angle),
            center_r * math.sin(angle),
            0.014,
        ]
        model.geom_size[geom] = [half_thick, half_tan, 0.011]
        model.geom_quat[geom] = [math.cos(angle / 2), 0.0, 0.0, math.sin(angle / 2)]


def _set_vial_diameter(model: mujoco.MjModel, diameter: float) -> None:
    radius = diameter / 2
    body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vial_body")
    cap = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vial_cap")
    model.geom_size[body][0] = radius
    if model.geom_size[cap][0] < radius:
        model.geom_size[cap][0] = radius


def _run(model, kind, value, grasp_offset=None, place_offset=None) -> dict:
    guard = guard_pick(
        model,
        grasp_offset=None if grasp_offset is None else np.array(grasp_offset, dtype=float),
        place_offset=None if place_offset is None else np.array(place_offset, dtype=float),
    )
    return {
        "kind": kind,
        "value": value,
        "label": guard["label"],
        "seated": guard["seated"],
        "deepest_penetration_m": guard["deepest_penetration_m"],
        "deepest_pair": guard["deepest_pair"],
        "flags": guard["flags"],
    }


def _vial_friction(model) -> float:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vial_body")
    return float(model.geom_friction[geom][0])


def _set_vial_friction(model, friction: float) -> None:
    for name in ("vial_body", "vial_cap"):
        geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        model.geom_friction[geom][0] = friction
