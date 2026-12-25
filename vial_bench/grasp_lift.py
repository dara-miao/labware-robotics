"""Lift the vial under several closed-gripper commands and record pad force."""

from __future__ import annotations

import mujoco

from vial_bench import grasp
from vial_bench.checks import guard_pick

CLOSE_COMMANDS = (0.14, 0.13, 0.12, 0.115, 0.11, 0.10)


def run_grasp_lift(model: mujoco.MjModel, commands=CLOSE_COMMANDS) -> list[dict]:
    """Close the gripper to each command and record whether the lift holds."""
    base = grasp.CLOSED_GRIPPER
    rows = []
    try:
        for command in commands:
            grasp.CLOSED_GRIPPER = float(command)
            guard = guard_pick(model)
            rows.append(
                {
                    "closed_gripper": float(command),
                    "label": guard["label"],
                    "stage": guard["stage"],
                    "grasped": bool(guard["grasped"]),
                    "lifted": bool(guard["lifted"]),
                    "seated": bool(guard["seated"]),
                    "peak_force_n": guard["peak_force_n"],
                    "peak_force_pair": guard["peak_force_pair"],
                    "deepest_penetration_m": guard["deepest_penetration_m"],
                    "trustworthy": bool(guard["trustworthy"]),
                    "flags": guard["flags"],
                }
            )
    finally:
        grasp.CLOSED_GRIPPER = base
    return rows
