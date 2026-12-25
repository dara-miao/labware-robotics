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


def test_holder_and_rack_holes_are_open_and_the_walls_collide():
    model, _ = load()
    for name in ("holder_visual", "rack_visual"):
        assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name) < 0

    holder = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")
    rack = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rack")
    for geom_id in range(model.ngeom):
        body = model.geom_bodyid[geom_id]
        if body not in (holder, rack):
            continue
        # Every drawn rack and holder geom is also a contact geom.
        assert model.geom_contype[geom_id] != 0
        assert model.geom_conaffinity[geom_id] != 0

    # A point in the middle of the holder hole, above the floor, is empty.
    hole = np.array([0.22, -0.055, 0.014])
    assert not _point_in_holder_or_rack(model, hole)
    # A point in the holder wall is solid.
    wall = np.array([0.22 + 0.01125, -0.055, 0.014])
    assert _point_in_holder_or_rack(model, wall)


def test_vial_dropped_into_the_holder_stays_in_the_hole():
    model, data = load()
    joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "vial_free")
    qadr = model.jnt_qposadr[joint]
    data.qpos[qadr : qadr + 3] = [0.22, -0.055, 0.040]
    data.qpos[qadr + 3 : qadr + 7] = [1, 0, 0, 0]
    data.qvel[:] = 0
    mujoco.mj_forward(model, data)
    for _ in range(1500):
        mujoco.mj_step(model, data)

    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    pos = data.xpos[vial]
    assert abs(pos[0] - 0.22) < 0.003
    assert abs(pos[1] + 0.055) < 0.003
    assert 0.002 < pos[2] < 0.006
    assert data.xmat[vial].reshape(3, 3)[2, 2] > 0.95


def _point_in_holder_or_rack(model, point) -> bool:
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    holder = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "holder")
    rack = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "rack")
    for geom_id in range(model.ngeom):
        if model.geom_bodyid[geom_id] not in (holder, rack):
            continue
        if model.geom_contype[geom_id] == 0:
            continue
        if _point_in_geom(model, data, geom_id, point):
            return True
    return False


def _point_in_geom(model, data, geom_id, point) -> bool:
    local = data.geom_xmat[geom_id].reshape(3, 3).T @ (point - data.geom_xpos[geom_id])
    size = model.geom_size[geom_id]
    geom_type = model.geom_type[geom_id]
    if geom_type == mujoco.mjtGeom.mjGEOM_BOX:
        return bool(np.all(np.abs(local) <= size + 1e-6))
    if geom_type == mujoco.mjtGeom.mjGEOM_CYLINDER:
        radial = np.hypot(local[0], local[1])
        return bool(radial <= size[0] + 1e-6 and abs(local[2]) <= size[1] + 1e-6)
    return False
