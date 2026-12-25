"""Cube slide and drag checks on a plane, using the bench contact defaults."""

from __future__ import annotations

import math

import mujoco
import numpy as np

CUBE_XML = """
<mujoco>
  <option timestep="{timestep}" gravity="0 0 -9.81" integrator="implicitfast" cone="{cone}"/>
  <worldbody>
    <geom name="plane" type="plane" size="2 2 0.1" friction="0.4 0.005 0.0001"/>
    <body name="cube" pos="0 0 0.1">
      <freejoint/>
      <geom name="cube" type="box" size="0.1 0.1 0.1" mass="1" friction="0.4 0.005 0.0001"/>
    </body>
  </worldbody>
</mujoco>
"""

SLIDE_HEADINGS_DEG = (0.0, 15.0, 30.0, 45.0)
SLIDE_CONES = ("pyramidal", "elliptic")
DRAG_TIMESTEPS = (0.002, 0.001, 0.0005)
DRAG_REFERENCE_TIMESTEP = 0.0001


def run_slide_checks(
    headings_deg=SLIDE_HEADINGS_DEG,
    cones=SLIDE_CONES,
    timestep: float = 0.002,
) -> list[dict]:
    """Slide a cube and record heading error, travel, and bounce."""
    rows = []
    for cone in cones:
        for heading in headings_deg:
            rows.append(slide_cube(heading, cone=cone, timestep=timestep))
    return rows


def slide_cube(
    heading_deg: float,
    cone: str = "pyramidal",
    timestep: float = 0.002,
    speed: float = 1.0,
    duration: float = 1.0,
) -> dict:
    model, data = _cube_model(timestep, cone)
    angle = math.radians(heading_deg)
    data.qvel[0] = speed * math.cos(angle)
    data.qvel[1] = speed * math.sin(angle)
    mujoco.mj_forward(model, data)
    start_z = float(data.qpos[2])
    max_z = start_z
    min_z = start_z
    for _ in range(int(round(duration / timestep))):
        mujoco.mj_step(model, data)
        z = float(data.qpos[2])
        max_z = max(max_z, z)
        min_z = min(min_z, z)
    end_heading = math.degrees(math.atan2(float(data.qpos[1]), float(data.qpos[0])))
    return {
        "cone": cone,
        "timestep": timestep,
        "start_heading_deg": heading_deg,
        "end_heading_deg": end_heading,
        "heading_error_deg": end_heading - heading_deg,
        "travel_m": float(math.hypot(float(data.qpos[0]), float(data.qpos[1]))),
        "max_bounce_m": max_z - start_z,
        "min_height_m": min_z,
    }


def run_drag_checks(timesteps=DRAG_TIMESTEPS, cone: str = "pyramidal") -> dict:
    """Drag a cube with a rising force and compare each timestep with a fine reference."""
    reference = drag_cube(DRAG_REFERENCE_TIMESTEP, cone=cone)
    rows = []
    for timestep in timesteps:
        traj = drag_cube(timestep, cone=cone)
        rows.append(
            {
                "cone": cone,
                "timestep": timestep,
                "end_x_m": traj[-1][1],
                "consistency_m_s": _consistency(traj, reference),
            }
        )
    return {
        "reference_timestep": DRAG_REFERENCE_TIMESTEP,
        "reference_end_x_m": reference[-1][1],
        "rows": rows,
    }


def drag_cube(
    timestep: float,
    cone: str = "pyramidal",
    duration: float = 1.0,
    force_n: float = 20.0,
) -> list[tuple[float, float, float, float]]:
    model, data = _cube_model(timestep, cone)
    body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "cube")
    traj = []
    steps = int(round(duration / timestep))
    for index in range(steps):
        time = (index + 1) * timestep
        data.xfrc_applied[body, 0] = force_n * min(1.0, time / duration)
        mujoco.mj_step(model, data)
        traj.append(
            (
                float(data.time),
                float(data.qpos[0]),
                float(data.qpos[1]),
                float(data.qpos[2]),
            )
        )
    return traj


def _cube_model(timestep: float, cone: str) -> tuple[mujoco.MjModel, mujoco.MjData]:
    model = mujoco.MjModel.from_xml_string(CUBE_XML.format(timestep=timestep, cone=cone))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def _consistency(traj, reference) -> float:
    times = np.array([row[0] for row in traj])
    xs = np.array([row[1] for row in traj])
    ref_t = np.array([row[0] for row in reference])
    ref_x = np.array([row[1] for row in reference])
    aligned = np.interp(times, ref_t, ref_x)
    dt = float(times[1] - times[0]) if len(times) > 1 else 0.0
    return float(np.sum(np.abs(xs - aligned)) * dt)
