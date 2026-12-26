"""Collision-shape checks and a contact guardrail for the vial pick."""

from __future__ import annotations

import math

import mujoco
import numpy as np

from vial_bench.pick import HOLDER_XY, RACK_XY, run_pick

VIAL_RADIUS = 0.0075
CAP_RADIUS = 0.0080
MAX_PENETRATION = 0.0015
# About 7 times the largest vial contact force measured on the current place batch.
MAX_FORCE = 20.0
# Post-release mechanical energy, per kilogram. Current runs stay well below this.
MAX_ENERGY_GAIN = 0.05
GRAVITY = 9.81
FLAGS = ("unstable", "penetration", "force", "energy", "arm_contact", "below_bench")


class ContactAudit:
    """Watch every step of a pick for contacts the arm should not produce."""

    def __init__(self, model: mujoco.MjModel):
        self.model = model
        self.vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
        self.pads = {
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "fixed_pad"),
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "moving_pad"),
        }
        self.deepest = 0.0
        self.deepest_pair = ("", "")
        self.peak_force = 0.0
        self.peak_force_pair = ("", "")
        self.foreign = set()
        self.unstable = False
        self.last_time = -np.inf
        self.energy_start = None
        self.energy_max = None
        self._force = np.empty(6)
        self._velocity = np.empty(6)

    def __call__(self, model: mujoco.MjModel, data: mujoco.MjData) -> None:
        if data.time < self.last_time:
            self.unstable = True
        if any(int(warning.number) for warning in data.warning):
            self.unstable = True
        self.last_time = float(data.time)

        step_force = 0.0
        step_pair = ("", "")
        pad_contact = False
        for index in range(data.ncon):
            contact = data.contact[index]
            if contact.dist < self.deepest:
                self.deepest = float(contact.dist)
                self.deepest_pair = (
                    _geom_name(model, contact.geom1),
                    _geom_name(model, contact.geom2),
                )
            bodies = {model.geom_bodyid[contact.geom1], model.geom_bodyid[contact.geom2]}
            geoms = {contact.geom1, contact.geom2}
            if self.vial not in bodies:
                continue
            mujoco.mj_contactForce(model, data, index, self._force)
            normal = abs(float(self._force[0]))
            step_force += normal
            if normal >= step_force - 1e-12:
                step_pair = (
                    _geom_name(model, contact.geom1),
                    _geom_name(model, contact.geom2),
                )
            if geoms & self.pads:
                pad_contact = True
            for geom_id in geoms:
                if geom_id in self.pads or model.geom_bodyid[geom_id] == self.vial:
                    continue
                name = _geom_name(model, geom_id)
                if name == "bench" or name.startswith(("rack_", "holder_")):
                    continue
                if model.geom_contype[geom_id] == 0:
                    continue
                self.foreign.add(name)

        if step_force > self.peak_force:
            self.peak_force = step_force
            self.peak_force_pair = step_pair

        if pad_contact:
            self.energy_start = None
            self.energy_max = None
            return

        energy = _vial_energy(model, data, self.vial, self._velocity)
        if self.energy_start is None:
            self.energy_start = energy
            self.energy_max = energy
        else:
            self.energy_max = max(self.energy_max, energy)

    def energy_gain(self) -> float:
        if self.energy_start is None or self.energy_max is None:
            return 0.0
        return float(self.energy_max - self.energy_start)

    def flags(self, vial_height: float) -> list[str]:
        failed = {
            "unstable": self.unstable,
            "penetration": self.deepest < -MAX_PENETRATION,
            "force": self.peak_force > MAX_FORCE,
            "energy": self.energy_gain() > MAX_ENERGY_GAIN,
            "arm_contact": bool(self.foreign),
            "below_bench": vial_height < -0.001,
        }
        return [name for name in FLAGS if failed[name]]

    def snapshot(self, vial_height: float) -> dict:
        flags = self.flags(vial_height)
        return {
            "deepest_penetration_m": self.deepest,
            "deepest_pair": self.deepest_pair,
            "peak_force_n": self.peak_force,
            "peak_force_pair": self.peak_force_pair,
            "energy_gain": self.energy_gain(),
            "foreign_contacts": sorted(self.foreign),
            "flags": flags,
            "trustworthy": flags == [],
        }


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
    start_nudge_m: float = 0.0,
) -> dict:
    """Run one pick and flag contacts the arm should not produce."""
    data = mujoco.MjData(model)
    audit = ContactAudit(model)
    original = mujoco.mj_step

    def step(step_model, step_data, *args, **kwargs):
        original(step_model, step_data, *args, **kwargs)
        audit(step_model, step_data)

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
            start_nudge_m=start_nudge_m,
        )
    finally:
        mujoco.mj_step = original

    reading = audit.snapshot(float(result.vial_pos[2]))
    return {
        "label": result.label,
        "seated": result.seated,
        "deepest_penetration_m": reading["deepest_penetration_m"],
        "deepest_pair": reading["deepest_pair"],
        "peak_force_n": reading["peak_force_n"],
        "peak_force_pair": reading["peak_force_pair"],
        "energy_gain": reading["energy_gain"],
        "foreign_contacts": reading["foreign_contacts"],
        "flags": reading["flags"],
        "trustworthy": reading["trustworthy"],
        "vial_pos": result.vial_pos,
        "upright": result.upright,
        "reason": result.reason,
        "stage": result.stage,
        "success": result.success,
        "grasped": result.grasped,
        "lifted": result.lifted,
        "held_at_place": result.held_at_place,
    }


def _vial_energy(model, data, vial: int, velocity: np.ndarray) -> float:
    mujoco.mj_objectVelocity(model, data, mujoco.mjtObj.mjOBJ_BODY, vial, velocity, 0)
    speed = float(np.linalg.norm(velocity[3:]))
    height = float(data.xipos[vial][2])
    return 0.5 * speed * speed + GRAVITY * height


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
    middle = np.array([[center[0], center[1], z]])
    hole_clear = not _in_any_geom(model, data, walls, middle).any()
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
    radii = np.linspace(0.004, 0.016, 800)
    points = np.column_stack([
        center[0] + radii * math.cos(angle),
        center[1] + radii * math.sin(angle),
        np.full(len(radii), z),
    ])
    hits = np.flatnonzero(_in_any_geom(model, data, walls, points))
    return float(radii[hits[0]]) if len(hits) else float("inf")


def _wall_misses(model, data, walls, center, radius, z) -> int:
    angles = [math.radians(deg) for deg in range(360)]
    points = np.array([
        [center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle), z]
        for angle in angles
    ])
    return int(np.count_nonzero(~_in_any_geom(model, data, walls, points)))


def _in_any_geom(model, data, geoms, points) -> np.ndarray:
    inside = np.zeros(len(points), dtype=bool)
    for geom_id in geoms:
        inside |= _points_in_geom(model, data, geom_id, points)
    return inside


def _points_in_geom(model, data, geom_id, points) -> np.ndarray:
    """Say which of the N x 3 world points are inside one geom."""
    local = (points - data.geom_xpos[geom_id]) @ data.geom_xmat[geom_id].reshape(3, 3)
    size = model.geom_size[geom_id]
    geom_type = model.geom_type[geom_id]
    if geom_type == mujoco.mjtGeom.mjGEOM_BOX:
        return np.all(np.abs(local) <= size + 1e-6, axis=1)
    if geom_type == mujoco.mjtGeom.mjGEOM_CYLINDER:
        radial = np.hypot(local[:, 0], local[:, 1])
        return (radial <= size[0] + 1e-6) & (np.abs(local[:, 2]) <= size[1] + 1e-6)
    if geom_type == mujoco.mjtGeom.mjGEOM_SPHERE:
        return np.linalg.norm(local, axis=1) <= size[0] + 1e-6
    if geom_type == mujoco.mjtGeom.mjGEOM_CAPSULE:
        radial = np.hypot(local[:, 0], local[:, 1])
        beyond = np.abs(local[:, 2]) > size[1] + 1e-6
        axial = np.where(beyond, np.abs(local[:, 2]) - size[1], 0.0)
        return np.hypot(radial, axial) <= size[0] + 1e-6
    return np.zeros(len(points), dtype=bool)
