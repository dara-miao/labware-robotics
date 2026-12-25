from pathlib import Path

import mujoco

from vial_bench.pick import run_pick
from vial_bench.trials import run_trials, summarize

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def test_nominal_attempt_is_labeled_seated():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    assert result.label == "seated"


def test_trial_batch_labels_every_attempt():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    rows = run_trials(model, place_offsets=((0.0, 0.0), (0.006, 0.0)))
    assert len(rows) == 2
    assert rows[0]["label"] == "seated"
    assert rows[0]["flags"] == []
    assert all(row["label"] for row in rows)
    assert all("deepest_penetration_m" in row for row in rows)
    assert sum(summarize(rows).values()) == 2
