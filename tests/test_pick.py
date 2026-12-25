from pathlib import Path

import mujoco

from vial_bench.pick import run_pick

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def test_scripted_pick_seats_the_vial():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    assert result.seated, (
        f"{result.reason}: pos={result.vial_pos}, upright={result.upright:.3f}"
    )
