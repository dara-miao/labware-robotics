from pathlib import Path

import mujoco

from vial_bench.checks import check_holder, check_rack, guard_pick
from vial_bench.pick import run_pick
from vial_bench.sweep import run_sweep

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def test_holder_opening_fits_the_vial_and_the_wall_is_closed():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    holder = check_holder(model)
    assert holder["hole_clear"]
    assert holder["body_fits"]
    assert holder["wall_closed"]
    assert holder["body_clearance_m"] > 0.0004


def test_rack_opening_fits_the_vial_and_the_wall_is_closed():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rack = check_rack(model)
    assert rack["hole_clear"]
    assert rack["body_fits"]
    assert rack["wall_closed"]
    assert rack["body_clearance_m"] > 0.0004


def test_nominal_pick_has_no_impossible_contact():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    guard = guard_pick(model)
    assert guard["seated"]
    assert guard["flags"] == []
    assert guard["foreign_contacts"] == []
    assert guard["peak_force_n"] < 20.0
    assert guard["energy_gain"] < 0.05


def test_tipped_place_flags_deep_penetration():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    guard = guard_pick(model, place_offset=[0.003, 0.0])
    assert guard["label"] == "tilted"
    assert "penetration" in guard["flags"]
    assert not guard["trustworthy"]


def test_nominal_carry_is_recorded_before_the_place():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    assert result.seated
    assert result.held_at_place


def test_sweep_records_a_label_for_each_assumed_number():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = run_sweep(model)
    assert rows
    assert all(row["label"] for row in rows)
    nominal = [row for row in rows if row["kind"] == "place_offset" and row["value"] == (0.0, 0.0)]
    assert nominal and nominal[0]["seated"]
    tight_close = [row for row in rows if row["kind"] == "closed_gripper" and row["value"] == 0.11]
    assert tight_close and not tight_close[0]["seated"]
    narrow_hole = [row for row in rows if row["kind"] == "holder_hole" and row["value"] == 0.0076]
    assert narrow_hole and not narrow_hole[0]["seated"]
    wide_vial = [row for row in rows if row["kind"] == "vial_diameter" and row["value"] == 0.0155]
    assert wide_vial and not wide_vial[0]["seated"]
