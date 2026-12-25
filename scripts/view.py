"""Open the bench scene in the MuJoCo viewer.

On macOS:
    mjpython scripts/view.py
"""

from pathlib import Path

import mujoco
import mujoco.viewer

SCENE = Path(__file__).resolve().parents[1] / "models" / "scene.xml"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.viewer.launch(model, data)


if __name__ == "__main__":
    main()
