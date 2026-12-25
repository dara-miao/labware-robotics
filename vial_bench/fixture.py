"""Lead-in holder used to test whether a wider mouth makes the place easier."""

from __future__ import annotations

import math
from pathlib import Path

import mujoco
import numpy as np

from vial_bench.checks import check_holder, guard_pick
from vial_bench.trials import DEFAULT_PLACE_OFFSETS

LEAD_IN_RADIUS = 0.0105
LEAD_IN_HALF_HEIGHT = 0.004
LEAD_IN_Z = 0.029


def compile_lead_in(scene: Path) -> mujoco.MjModel:
    """Add an open upper ring above the holder. The lower hole stays open."""
    spec = mujoco.MjSpec.from_file(str(scene))
    holder = spec.body("holder")
    count = 16
    half_thick = 0.003
    center_r = LEAD_IN_RADIUS + half_thick
    outer_r = LEAD_IN_RADIUS + 2 * half_thick
    half_tan = outer_r * math.tan(math.pi / count) + 0.00025
    for index in range(count):
        angle = 2 * math.pi * index / count
        geom = holder.add_geom()
        geom.name = f"holder_lead_{index}"
        geom.type = mujoco.mjtGeom.mjGEOM_BOX
        geom.size = [half_thick, half_tan, LEAD_IN_HALF_HEIGHT]
        geom.pos = [center_r * math.cos(angle), center_r * math.sin(angle), LEAD_IN_Z]
        geom.quat = [math.cos(angle / 2), 0.0, 0.0, math.sin(angle / 2)]
        geom.friction = [0.8, 0.005, 0.0001]
        geom.material = "holder"
    return spec.compile()


def check_lead_in(model: mujoco.MjModel) -> dict:
    """Measure the lower hole and confirm the lead-in ring is present and open."""
    lower = check_holder(model)
    leads = [
        geom_id
        for geom_id in range(model.ngeom)
        if (mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom_id) or "").startswith("holder_lead_")
    ]
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    mouth = np.array([0.22, -0.055, LEAD_IN_Z])
    mouth_clear = not any(_point_in_geom(model, data, geom_id, mouth) for geom_id in leads)
    return {
        "lower_hole": lower,
        "lead_count": len(leads),
        "mouth_clear": mouth_clear,
        "lead_in_radius_m": LEAD_IN_RADIUS,
    }


def run_fixture_batch(model: mujoco.MjModel) -> list[dict]:
    rows = []
    for offset in DEFAULT_PLACE_OFFSETS:
        guard = guard_pick(model, place_offset=np.array(offset, dtype=float))
        rows.append(
            {
                "place_offset": tuple(float(v) for v in offset),
                "label": guard["label"],
                "stage": guard["stage"],
                "seated": guard["seated"],
                "trustworthy": guard["trustworthy"],
                "deepest_penetration_m": guard["deepest_penetration_m"],
                "flags": guard["flags"],
            }
        )
    return rows


def _point_in_geom(model, data, geom_id, point) -> bool:
    local = data.geom_xmat[geom_id].reshape(3, 3).T @ (point - data.geom_xpos[geom_id])
    size = model.geom_size[geom_id]
    if model.geom_type[geom_id] == mujoco.mjtGeom.mjGEOM_BOX:
        return bool(np.all(np.abs(local) <= size + 1e-6))
    return False
