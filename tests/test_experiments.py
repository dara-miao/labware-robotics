from pathlib import Path

import mujoco
import numpy as np

from vial_bench.fixture import check_lead_in
from vial_bench.noise import run_pose_noise
from vial_bench.observe import compare_observations
from vial_bench.physics import tune_physics
from vial_bench.pick import run_pick, stage_of
from vial_bench.randomize import apply_randomization, restore_random, snapshot_random
from vial_bench.recover import run_recovery
from vial_bench.scene import load_model
from vial_bench.sim2real import compare_sim_to_real
from vial_bench.stability import run_stability
from vial_bench.sysid import identify_vial_friction

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def test_nominal_pick_reports_stage_and_success_check():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    assert result.seated
    assert result.stage == "done"
    assert result.success["seated"]
    assert result.success["in_hole"]
    assert result.success["upright"]
    assert result.success["released"]
    assert stage_of(result) == "done"


def test_physics_tune_keeps_the_nominal_seat_on_the_default_setting():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = tune_physics(model)
    default = [row for row in rows if row["setting"] == "default"]
    assert default and default[0]["seated"]
    assert all(row["label"] and row["stage"] for row in rows)


def test_stability_check_compares_each_place_offset():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    result = run_stability(model, place_offsets=((0.0, 0.0), (0.006, 0.0)))
    assert len(result["comparisons"]) == 2
    assert result["comparisons"][0]["labels"]["default"] == "seated"


def test_zero_pose_noise_still_seats_the_vial():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = run_pose_noise(model, seeds=(1,))
    zero = [row for row in rows if row["pose_noise_m"] == 0.0]
    assert zero and zero[0]["seated"]


def test_lead_in_holder_keeps_the_lower_hole_open():
    model = load_model(lead_in=True)
    checked = check_lead_in(model)
    assert checked["lead_count"] == 16
    assert checked["mouth_clear"]
    assert checked["lower_hole"]["hole_clear"]
    assert checked["lower_hole"]["wall_closed"]


def test_randomization_can_be_restored():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    saved = snapshot_random(model)
    apply_randomization(model, np.random.default_rng(1))
    restore_random(model, saved)
    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    assert abs(float(model.body_mass[vial]) - saved["mass"]) < 1e-9


def test_recovery_records_the_first_label_and_the_retry():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = run_recovery(model, place_offsets=((0.006, 0.0),))
    assert rows[0]["first_label"]
    assert rows[0]["recovered_label"]


def test_sysid_keeps_the_scene_friction_and_recovers_the_contact_time():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    result = identify_vial_friction(model)
    assert result["scene_friction"] in result["matching_frictions"]
    assert result["contact"]["best_timeconst"] == result["contact"]["scene_timeconst"]


def test_sensor_and_privileged_views_use_the_same_seat_check():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    compared = compare_observations(model, data, pose_noise_m=0.0)
    assert result.seated
    assert compared["privileged"]["success"]["seated"]
    assert compared["success_agrees"]


def test_sim_to_real_path_waits_for_real_runs():
    comparison = compare_sim_to_real([{"label": "seated"}], real_rows=[])
    assert comparison["status"] == "waiting_for_real_runs"
    assert comparison["same_success_check"]
