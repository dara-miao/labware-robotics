"""Repeated insertion trials with a planned place error."""

from __future__ import annotations

import math

import mujoco
import numpy as np

from vial_bench.checks import guard_pick
from vial_bench.physics import restore, snapshot

INSERT_SIGMAS_M = (0.001, 0.002)
INSERT_TRIALS = 60
INSERT_SEED = 7
CONTACT_TRIALS = 30
CONTACT_SEED = 11


def run_nominal_repeats(model: mujoco.MjModel, trials: int = 20) -> dict:
    """Repeat the centered pick and record whether the seat stays the same."""
    rows = []
    for index in range(trials):
        guard = guard_pick(model)
        row = _trial_row(0.0, index, np.zeros(2), guard)
        row["vial_pos"] = tuple(float(v) for v in guard["vial_pos"])
        rows.append(row)
    seated = sum(1 for row in rows if row["seated"])
    poses = np.array([row["vial_pos"] for row in rows], dtype=float)
    labels = {}
    for row in rows:
        labels[row["label"]] = labels.get(row["label"], 0) + 1
    return {
        "trials": trials,
        "seated": seated,
        "labels": labels,
        "peak_force_n": rows[0]["peak_force_n"] if rows else 0.0,
        "deepest_penetration_m": rows[0]["deepest_penetration_m"] if rows else 0.0,
        "pose_delta_m": 0.0 if len(rows) < 2 else float(np.max(np.linalg.norm(poses - poses[0], axis=1))),
        "rows": rows,
    }


def run_insert_trials(
    model: mujoco.MjModel,
    sigmas=INSERT_SIGMAS_M,
    trials: int = INSERT_TRIALS,
    seed: int = INSERT_SEED,
) -> list[dict]:
    """Place the vial with a Gaussian hole error and score each trial."""
    rng = np.random.default_rng(seed)
    rows = []
    for sigma in sigmas:
        batch = []
        for index in range(trials):
            offset = rng.normal(0.0, sigma, size=2)
            guard = guard_pick(model, place_offset=offset)
            batch.append(_trial_row(sigma, index, offset, guard))
        rows.append(_summarize(sigma, batch))
    return rows


def run_contact_random_inserts(
    model: mujoco.MjModel,
    trials: int = CONTACT_TRIALS,
    seed: int = CONTACT_SEED,
    sigma: float = 0.001,
) -> dict:
    """Repeat the 1 mm insertion set while contact stiffness and friction change."""
    saved = snapshot(model)
    friction = model.geom_friction.copy()
    rng = np.random.default_rng(seed)
    rows = []
    try:
        for index in range(trials):
            restore(model, saved)
            model.geom_friction[:] = friction
            solref = float(rng.uniform(0.01, 0.04))
            vial_friction = float(rng.uniform(0.3, 0.8))
            holder_friction = float(rng.uniform(0.4, 0.9))
            model.geom_solref[:, 0] = solref
            _set_friction(model, "vial_body", vial_friction)
            _set_friction(model, "vial_cap", vial_friction)
            for geom_id in range(model.ngeom):
                name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom_id) or ""
                if name.startswith("holder_"):
                    model.geom_friction[geom_id][0] = holder_friction
            offset = rng.normal(0.0, sigma, size=2)
            guard = guard_pick(model, place_offset=offset)
            row = _trial_row(sigma, index, offset, guard)
            row["solref"] = solref
            row["vial_friction"] = vial_friction
            row["holder_friction"] = holder_friction
            rows.append(row)
    finally:
        restore(model, saved)
        model.geom_friction[:] = friction
    seated = sum(1 for row in rows if row["seated"])
    return {
        "trials": trials,
        "sigma_m": sigma,
        "seated": seated,
        "success_rate": seated / trials,
        "wilson_95": wilson_interval(seated, trials),
        "rows": rows,
    }


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    if trials <= 0:
        return (0.0, 0.0)
    phat = successes / trials
    denom = 1.0 + z * z / trials
    center = (phat + z * z / (2.0 * trials)) / denom
    half = z * math.sqrt(phat * (1.0 - phat) / trials + z * z / (4.0 * trials * trials)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _trial_row(sigma: float, index: int, offset: np.ndarray, guard: dict) -> dict:
    return {
        "sigma_m": sigma,
        "trial": index,
        "place_offset": (float(offset[0]), float(offset[1])),
        "label": guard["label"],
        "stage": guard["stage"],
        "seated": bool(guard["seated"]),
        "trustworthy": bool(guard["trustworthy"]),
        "deepest_penetration_m": guard["deepest_penetration_m"],
        "peak_force_n": guard["peak_force_n"],
        "flags": guard["flags"],
    }


def _summarize(sigma: float, rows: list[dict]) -> dict:
    seated = sum(1 for row in rows if row["seated"])
    trusted = sum(1 for row in rows if row["seated"] and row["trustworthy"])
    forces = [row["peak_force_n"] for row in rows]
    labels = {}
    for row in rows:
        labels[row["label"]] = labels.get(row["label"], 0) + 1
    return {
        "sigma_m": sigma,
        "trials": len(rows),
        "seated": seated,
        "trusted_seats": trusted,
        "success_rate": seated / len(rows),
        "wilson_95": wilson_interval(seated, len(rows)),
        "labels": labels,
        "peak_force_min_n": min(forces),
        "peak_force_max_n": max(forces),
        "rows": rows,
    }


def _set_friction(model: mujoco.MjModel, name: str, friction: float) -> None:
    geom = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
    model.geom_friction[geom][0] = friction
