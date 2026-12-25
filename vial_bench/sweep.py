"""Vary assumed pick numbers and record whether the vial seats."""

from __future__ import annotations

import mujoco
import numpy as np

from vial_bench import grasp
from vial_bench.checks import guard_pick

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
    return rows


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
