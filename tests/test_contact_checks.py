from vial_bench.contact_slide import slide_cube
from vial_bench.grasp_lift import run_grasp_lift
from vial_bench.insert_trials import wilson_interval
from vial_bench.scene import load_model
from vial_bench.search_place import search_offsets


def test_pyramidal_slide_turns_a_fifteen_degree_heading():
    row = slide_cube(15.0, cone="pyramidal", timestep=0.002)
    assert abs(row["heading_error_deg"]) > 5.0


def test_elliptic_slide_keeps_a_fifteen_degree_heading():
    row = slide_cube(15.0, cone="elliptic", timestep=0.002)
    assert abs(row["heading_error_deg"]) < 1.0


def test_wilson_interval_covers_a_known_rate():
    low, high = wilson_interval(49, 60)
    assert low < 49 / 60 < high
    assert 0.0 <= low <= high <= 1.0


def test_search_grid_uses_two_and_a_half_millimetre_steps():
    offsets = search_offsets()
    assert offsets[0] == (0.0, 0.0)
    assert (0.0025, 0.0) in offsets
    assert (0.005, 0.005) in offsets


def test_default_close_still_lifts_the_vial():
    model = load_model()
    rows = run_grasp_lift(model, commands=(0.12,))
    assert rows[0]["lifted"]
    assert rows[0]["seated"]
