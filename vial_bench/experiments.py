"""Run the bench experiments and write a reusable trial log."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import mujoco

from vial_bench.checks import guard_pick
from vial_bench.fixture import check_lead_in, run_fixture_batch
from vial_bench.geometry import run_geometry
from vial_bench.logbook import attempt_row, write_log
from vial_bench.noise import run_pose_noise
from vial_bench.observe import compare_observations
from vial_bench.physics import tune_physics
from vial_bench.pick import run_pick
from vial_bench.randomize import run_randomized
from vial_bench.recover import run_recovery
from vial_bench.repeat import run_negative_control, run_noise_floor, run_repeats
from vial_bench.scene import load_model
from vial_bench.sim2real import compare_sim_to_real
from vial_bench.stability import run_stability
from vial_bench.sysid import identify_vial_friction
from vial_bench.trials import run_trials

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "artifacts" / "trial_log.jsonl"


def run_all(log_path: Path | None = None) -> dict:
    model = load_model()
    lead = load_model(lead_in=True)
    nominal = guard_pick(model)
    data = mujoco.MjData(model)
    run_pick(model, data)

    physics = tune_physics(model)
    stability = run_stability(model)
    noise = run_pose_noise(model)
    fixture = run_fixture_batch(lead)
    recovery = run_recovery(model)
    randomized = run_randomized(model)
    sysid = identify_vial_friction(model)
    observations = compare_observations(model, data)
    baseline = run_trials(model)
    sim2real = compare_sim_to_real(baseline)
    repeats = run_repeats(model)
    noise_floor = run_noise_floor(model)
    negative = run_negative_control(model)
    geometry = run_geometry()

    rows = [attempt_row("nominal", nominal)]
    for row in physics:
        rows.append({"experiment": "physics", **row, "source": "simulation"})
    for row in stability["comparisons"]:
        rows.append({"experiment": "stability", **row, "source": "simulation"})
    for row in noise:
        rows.append({"experiment": "pose_noise", **row, "source": "simulation"})
    for row in fixture:
        rows.append({"experiment": "fixture", **row, "source": "simulation"})
    for row in recovery:
        rows.append({"experiment": "recovery", **row, "source": "simulation"})
    for row in randomized:
        rows.append({"experiment": "randomize", **row, "source": "simulation"})
    for row in repeats["baseline"]:
        rows.append({"experiment": "repeat", **row, "source": "simulation"})
    for row in noise_floor["baseline"]:
        rows.append({"experiment": "noise_floor", **row, "source": "simulation"})
    for row in negative["baseline"]:
        rows.append({"experiment": "negative_control", **row, "source": "simulation"})
    for variant in geometry["rows"]:
        for row in variant["attempts"]:
            rows.append({"experiment": "geometry", "variant": variant["variant"], **row, "source": "simulation"})
    path = write_log(LOG_PATH if log_path is None else log_path, rows)

    return {
        "nominal": nominal,
        "physics": physics,
        "stability": stability,
        "pose_noise": noise,
        "fixture": {
            "check": check_lead_in(lead),
            "rows": fixture,
            "counts": dict(Counter(row["label"] for row in fixture)),
        },
        "recovery": recovery,
        "randomize": {
            "rows": randomized,
            "counts": dict(Counter(row["label"] for row in randomized)),
        },
        "sysid": sysid,
        "observations": observations,
        "sim2real": sim2real,
        "repeats": repeats,
        "noise_floor": noise_floor,
        "negative_control": negative,
        "geometry": geometry,
        "baseline_counts": dict(Counter(row["label"] for row in baseline)),
        "log_path": str(path),
    }
