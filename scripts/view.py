"""Open the bench scene with inspection toggles.

On macOS:
    mjpython scripts/view.py

Keys:
    1  contact trust
    2  success check
    3  failure label and stage
    4  sim-to-real path
    P  start pick-and-place
    F  switch the lead-in holder
    D  randomize and start pick-and-place
    N  add 2 mm pose noise
    R  reset
"""

import time

import mujoco
import mujoco.viewer
import numpy as np

from vial_bench.checks import MAX_PENETRATION
from vial_bench.inspect import Inspector
from vial_bench.pick import run_pick
from vial_bench.randomize import apply_randomization, restore_random, snapshot_random
from vial_bench.scene import load_model


def main() -> None:
    state = {
        "lead_in": False,
        "noise": 0.0,
        "random": False,
        "run_pick": False,
        "reset": False,
        "reload": False,
    }
    inspector = Inspector()

    def on_key(keycode: int) -> None:
        if keycode == ord("1"):
            inspector.toggle("contact")
        elif keycode == ord("2"):
            inspector.toggle("success")
        elif keycode == ord("3"):
            inspector.toggle("label")
        elif keycode == ord("4"):
            inspector.toggle("sim2real")
        elif keycode in (ord("P"), ord("p")):
            state["run_pick"] = True
        elif keycode in (ord("F"), ord("f")):
            state["lead_in"] = not state["lead_in"]
            state["reload"] = True
        elif keycode in (ord("D"), ord("d")):
            state["random"] = True
            state["run_pick"] = True
        elif keycode in (ord("N"), ord("n")):
            state["noise"] = 0.0 if state["noise"] else 0.002
        elif keycode in (ord("R"), ord("r")):
            state["reset"] = True

    while True:
        model = load_model(lead_in=state["lead_in"])
        data = mujoco.MjData(model)
        saved = snapshot_random(model)
        _reset(model, data)
        inspector.last_guard = None
        state["reload"] = False
        state["reset"] = False
        rng = np.random.default_rng(3)

        with mujoco.viewer.launch_passive(model, data, key_callback=on_key) as viewer:
            while viewer.is_running() and not state["reload"]:
                if state["reset"]:
                    restore_random(model, saved)
                    _reset(model, data)
                    inspector.last_guard = None
                    state["reset"] = False
                if state["run_pick"]:
                    delay = 0.0
                    if state["random"]:
                        restore_random(model, saved)
                        draw = apply_randomization(model, rng)
                        delay = draw["actuator_delay_s"]
                        state["random"] = False
                    inspector.finish(
                        _run_visible_pick(
                            model,
                            data,
                            viewer,
                            inspector,
                            delay,
                            state["noise"],
                            rng,
                        )
                    )
                    state["run_pick"] = False
                inspector.note_contacts(model, data)
                with viewer.lock():
                    viewer.set_texts(inspector.overlay(model, data))
                    viewer.sync()
                time.sleep(0.01)
        if not state["reload"]:
            break


def _run_visible_pick(model, data, viewer, inspector, delay, noise, rng) -> dict:
    deepest = 0.0
    deepest_pair = ("", "")

    def on_step(step_model, step_data):
        nonlocal deepest, deepest_pair
        for index in range(step_data.ncon):
            contact = step_data.contact[index]
            if contact.dist < deepest:
                deepest = float(contact.dist)
                deepest_pair = (
                    mujoco.mj_id2name(step_model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom1) or "",
                    mujoco.mj_id2name(step_model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom2) or "",
                )
        inspector.note_contacts(step_model, step_data)
        if viewer.is_running():
            with viewer.lock():
                viewer.set_texts(inspector.overlay(step_model, step_data))
                viewer.sync()

    result = run_pick(
        model,
        data,
        actuator_delay_s=delay,
        pose_noise_m=noise,
        rng=rng,
        on_step=on_step,
    )
    flags = []
    if deepest < -MAX_PENETRATION:
        flags.append("penetration")
    if result.vial_pos[2] < -0.001:
        flags.append("below_bench")
    return {
        "label": result.label,
        "stage": result.stage,
        "seated": result.seated,
        "reason": result.reason,
        "success": result.success,
        "trustworthy": flags == [],
        "flags": flags,
        "deepest_penetration_m": deepest,
        "deepest_pair": deepest_pair,
    }


def _reset(model, data) -> None:
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.mj_forward(model, data)


if __name__ == "__main__":
    main()
