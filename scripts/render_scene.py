"""Load the bench scene, let the vial settle, and save camera views."""

from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "models" / "scene.xml"
OUT = ROOT / "artifacts"


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    data.ctrl[:] = data.qpos[: model.nu]
    mujoco.mj_forward(model, data)

    for _ in range(500):
        mujoco.mj_step(model, data)

    vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
    print(f"vial position after settle: {data.xpos[vial]}")
    print(f"contacts: {data.ncon}")

    OUT.mkdir(exist_ok=True)
    try:
        renderer = mujoco.Renderer(model, height=480, width=640)
    except Exception as exc:
        raise SystemExit(
            "The scene settled, but this machine has no usable OpenGL context "
            f"for offscreen rendering ({exc}). Open the viewer instead."
        ) from exc
    for camera in ("bench", "wide", "room", "top"):
        renderer.update_scene(data, camera=camera)
        image = renderer.render()
        path = OUT / f"scene_{camera}.png"
        _write_png(path, image)
        print(f"wrote {path}")
    renderer.close()


def _write_png(path: Path, image: np.ndarray) -> None:
    try:
        import imageio.v3 as iio
    except ImportError:
        # Minimal PNG writer so the scene can be checked without extra packages.
        _write_png_stdlib(path, image)
        return
    iio.imwrite(path, image)


def _write_png_stdlib(path: Path, image: np.ndarray) -> None:
    import struct
    import zlib

    height, width, _ = image.shape
    raw = b"".join(b"\x00" + image[row].tobytes() for row in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


if __name__ == "__main__":
    main()
