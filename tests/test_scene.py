from pathlib import Path

import mujoco
import numpy as np

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def load():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.mj_forward(model, data)
    return model, data


def test_scene_loads_with_arm_vial_rack_and_holder():
    model, data = load()
    for name in ("vial", "rack", "holder", "base"):
        assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name) >= 0
    assert model.nu == 6
    assert data.ncon >= 0


def test_vial_settles_in_the_rack():
    model, data = load()
    for _ in range(500):
        mujoco.mj_step(model, data)

    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pos = data.xpos[vial]
    # Still over the rack well, standing up, and not launched off the bench.
    assert abs(pos[0] - 0.22) < 0.004
    assert abs(pos[1] - 0.055) < 0.004
    assert 0.002 < pos[2] < 0.012
    up = data.xmat[vial].reshape(3, 3)[:, 2]
    assert up[2] > 0.95
    assert np.isfinite(data.qpos).all()
    # The rest pose is held. Position actuators otherwise pull the arm to zero.
    assert abs(data.qpos[1] - (-1.2238)) < 0.05
