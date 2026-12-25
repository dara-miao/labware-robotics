"""Rebuild the rack and holder walls with another collision shape."""

from __future__ import annotations

import math
from pathlib import Path

import mujoco
import numpy as np

from vial_bench.checks import check_holder, check_rack, guard_pick
from vial_bench.scene import SCENE
from vial_bench.trials import DEFAULT_PLACE_OFFSETS

# Each variant keeps the same inner radius. Only the collision pieces change.
WALL_VARIANTS = (
    {"name": "boxes_16", "kind": "scene"},
    {"name": "boxes_32", "kind": "boxes", "holder_count": 32, "rack_count": 24},
    {"name": "capsules_24", "kind": "capsules", "holder_count": 24, "rack_count": 20, "radius": 0.0025},
    {"name": "spheres_24", "kind": "spheres", "holder_count": 24, "rack_count": 20, "radius": 0.0025},
)


def load_wall_variant(variant: dict, scene: Path | None = None) -> mujoco.MjModel:
    scene = SCENE if scene is None else scene
    if variant.get("kind") == "scene":
        return mujoco.MjModel.from_xml_path(str(scene))
    spec = mujoco.MjSpec.from_file(str(scene))
    _rebuild_walls(
        spec,
        "holder",
        "holder_wall_",
        variant["kind"],
        int(variant["holder_count"]),
        0.00825,
        0.011,
        0.014,
        "holder",
        float(variant.get("radius", 0.003)),
    )
    _rebuild_walls(
        spec,
        "rack",
        "rack_wall_",
        variant["kind"],
        int(variant["rack_count"]),
        0.0085,
        0.006,
        0.008,
        "rack",
        float(variant.get("radius", 0.003)),
    )
    return spec.compile()


def run_geometry(place_offsets=DEFAULT_PLACE_OFFSETS) -> dict:
    """Repeat the place batch on each wall shape and compare labels with the current boxes."""
    baseline = None
    rows = []
    for variant in WALL_VARIANTS:
        model = load_wall_variant(variant)
        holder = check_holder(model)
        rack = check_rack(model)
        labels = []
        attempts = []
        for offset in place_offsets:
            guard = guard_pick(model, place_offset=np.array(offset, dtype=float))
            labels.append(guard["label"])
            attempts.append(
                {
                    "place_offset": tuple(float(v) for v in offset),
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "seated": guard["seated"],
                    "trustworthy": guard["trustworthy"],
                    "deepest_penetration_m": guard["deepest_penetration_m"],
                    "peak_force_n": guard["peak_force_n"],
                    "flags": guard["flags"],
                }
            )
        if baseline is None:
            baseline = labels
        changed = sum(left != right for left, right in zip(baseline, labels))
        rows.append(
            {
                "variant": variant["name"],
                "labels": labels,
                "changed_from_boxes_16": changed,
                "holder_opening_m": [holder["opening_min_m"], holder["opening_max_m"]],
                "rack_opening_m": [rack["opening_min_m"], rack["opening_max_m"]],
                "holder_closed": holder["wall_closed"] and holder["hole_clear"],
                "rack_closed": rack["wall_closed"] and rack["hole_clear"],
                "attempts": attempts,
            }
        )
    return {
        "baseline_labels": baseline,
        "rows": rows,
        "nominal_survives": all(row["labels"][0] == "seated" for row in rows),
    }


def _rebuild_walls(spec, body_name, prefix, kind, count, inner_r, half_h, z, material, radius) -> None:
    body = spec.body(body_name)
    for geom in [geom for geom in list(body.geoms) if geom.name.startswith(prefix)]:
        spec.delete(geom)
    if kind == "boxes":
        half_thick = 0.003
        center_r = inner_r + half_thick
        outer_r = inner_r + 2 * half_thick
        half_tan = outer_r * math.tan(math.pi / count) + 0.00025
        for index in range(count):
            angle = 2 * math.pi * index / count
            geom = body.add_geom()
            geom.name = f"{prefix}{index}"
            geom.type = mujoco.mjtGeom.mjGEOM_BOX
            geom.size = [half_thick, half_tan, half_h]
            geom.pos = [center_r * math.cos(angle), center_r * math.sin(angle), z]
            geom.quat = [math.cos(angle / 2), 0.0, 0.0, math.sin(angle / 2)]
            geom.friction = [0.8, 0.005, 0.0001]
            geom.material = material
        return
    if kind == "capsules":
        center_r = inner_r + radius
        for index in range(count):
            angle = 2 * math.pi * index / count
            geom = body.add_geom()
            geom.name = f"{prefix}{index}"
            geom.type = mujoco.mjtGeom.mjGEOM_CAPSULE
            geom.size = [radius, half_h, 0.0]
            geom.pos = [center_r * math.cos(angle), center_r * math.sin(angle), z]
            geom.friction = [0.8, 0.005, 0.0001]
            geom.material = material
        return
    if kind == "spheres":
        center_r = inner_r + radius
        layers = max(2, int(math.ceil((2 * half_h) / radius)))
        heights = np.linspace(z - half_h + radius, z + half_h - radius, layers)
        index = 0
        for height in heights:
            for spoke in range(count):
                angle = 2 * math.pi * spoke / count
                geom = body.add_geom()
                geom.name = f"{prefix}{index}"
                geom.type = mujoco.mjtGeom.mjGEOM_SPHERE
                geom.size = [radius, 0.0, 0.0]
                geom.pos = [center_r * math.cos(angle), center_r * math.sin(angle), float(height)]
                geom.friction = [0.8, 0.005, 0.0001]
                geom.material = material
                index += 1
        return
    raise ValueError(f"unknown wall kind: {kind}")
