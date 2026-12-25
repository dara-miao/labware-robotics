"""Run one scripted pick and place, and print how it ended."""

from pathlib import Path

import mujoco

from vial_bench.pick import run_pick

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    result = run_pick(model, data)
    print(f"seated: {result.seated}")
    print(f"reason: {result.reason}")
    print(f"vial position: {result.vial_pos}")
    print(f"upright: {result.upright:.3f}")


if __name__ == "__main__":
    main()
