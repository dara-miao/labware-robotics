from pathlib import Path

import mujoco

from vial_bench.geometry import load_wall_variant, run_geometry
from vial_bench.repeat import run_negative_control, run_noise_floor, run_repeats

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def test_matched_repeats_keep_the_place_labels():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    result = run_repeats(model, place_offsets=((0.0, 0.0), (0.006, 0.0)))
    assert result["changed_count"] == 0
    assert result["labels_before"] == result["labels_after"]
    assert result["labels_before"][0] == "seated"


def test_noise_floor_keeps_the_nominal_seat():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    result = run_noise_floor(model, place_offsets=((0.0, 0.0),), nudge_m=1e-6)
    assert result["changed_count"] == 0
    assert result["labels_after"] == ["seated"]


def test_visual_negative_control_keeps_the_place_labels():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    result = run_negative_control(model, place_offsets=((0.0, 0.0), (0.006, 0.0)))
    assert result["collides"] is False
    assert result["changed_count"] == 0
    assert result["labels_before"][0] == "seated"


def test_wall_variant_keeps_the_holder_hole_open():
    model = load_wall_variant(
        {"name": "capsules_24", "kind": "capsules", "holder_count": 24, "rack_count": 20, "radius": 0.0025}
    )
    from vial_bench.checks import check_holder

    holder = check_holder(model)
    assert holder["hole_clear"]
    assert holder["body_fits"]


def test_geometry_check_repeats_the_centered_place():
    result = run_geometry(place_offsets=((0.0, 0.0),))
    assert result["nominal_survives"]
    assert result["rows"][0]["variant"] == "boxes_16"
    assert result["rows"][0]["labels"] == ["seated"]
