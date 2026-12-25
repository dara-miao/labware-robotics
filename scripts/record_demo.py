"""Record the nominal pick and place from the wide camera."""

from pathlib import Path

import mujoco
import numpy as np

from vial_bench.pick import run_pick

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "models" / "scene.xml"
OUT = ROOT / "artifacts"
FPS = 24
# The first move from the rest pose swings the arm through a wide arc.
# Start the recording once the arm is above the rack and the pick is clean.
START_S = 1.5


def main() -> None:
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    renderer = mujoco.Renderer(model, height=540, width=720)
    frames: list[np.ndarray] = []
    next_frame = START_S
    step = mujoco.mj_step

    def capture(model: mujoco.MjModel, data: mujoco.MjData) -> None:
        nonlocal next_frame
        step(model, data)
        if data.time + 1e-9 < START_S:
            return
        if data.time + 1e-9 >= next_frame:
            renderer.update_scene(data, camera="wide")
            frames.append(renderer.render().copy())
            next_frame += 1.0 / FPS

    mujoco.mj_step = capture
    try:
        result = run_pick(model, data)
    finally:
        mujoco.mj_step = step
        renderer.close()

    if not result.seated:
        raise SystemExit(f"The demo pick did not seat the vial: {result.reason}")

    OUT.mkdir(exist_ok=True)
    frame_dir = OUT / "demo_frames"
    frame_dir.mkdir(exist_ok=True)
    for index, frame in enumerate(frames):
        _write_png(frame_dir / f"frame_{index:04d}.png", frame)
    print(f"seated: {result.seated}")
    print(f"frames: {len(frames)}")
    print(f"wrote {frame_dir}")


def _write_png(path: Path, image: np.ndarray) -> None:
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
