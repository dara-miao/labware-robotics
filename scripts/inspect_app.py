"""Open a browser inspector for the bench scene.

    python scripts/inspect_app.py
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import mujoco
import numpy as np

from vial_bench.checks import MAX_PENETRATION
from vial_bench.inspect import Inspector
from vial_bench.pick import run_pick
from vial_bench.randomize import apply_randomization, restore_random, snapshot_random
from vial_bench.render import render_camera
from vial_bench.scene import load_model

HOST = "127.0.0.1"
PORT = 8765
ROOT = Path(__file__).resolve().parents[1]


class Bench:
    def __init__(self):
        self.lead_in = False
        self.noise = 0.0
        self.inspector = Inspector()
        self.rng = np.random.default_rng(3)
        self.reload()

    def reload(self) -> None:
        self.model = load_model(lead_in=self.lead_in)
        self.data = mujoco.MjData(self.model)
        self.saved = snapshot_random(self.model)
        self.reset()

    def reset(self) -> None:
        restore_random(self.model, self.saved)
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        self.data.ctrl[:] = self.data.qpos[: self.model.nu]
        mujoco.mj_forward(self.model, self.data)
        self.inspector.last_guard = None
        self.inspector.note_contacts(self.model, self.data)

    def run_pick(self, randomize: bool = False) -> None:
        delay = 0.0
        if randomize:
            restore_random(self.model, self.saved)
            draw = apply_randomization(self.model, self.rng)
            delay = draw["actuator_delay_s"]
        deepest = 0.0
        deepest_pair = ("", "")

        def on_step(model, data):
            nonlocal deepest, deepest_pair
            for index in range(data.ncon):
                contact = data.contact[index]
                if contact.dist < deepest:
                    deepest = float(contact.dist)
                    deepest_pair = (
                        mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom1) or "",
                        mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom2) or "",
                    )
            self.inspector.note_contacts(model, data)

        result = run_pick(
            self.model,
            self.data,
            actuator_delay_s=delay,
            pose_noise_m=self.noise,
            rng=self.rng,
            on_step=on_step,
        )
        flags = []
        if deepest < -MAX_PENETRATION:
            flags.append("penetration")
        if result.vial_pos[2] < -0.001:
            flags.append("below_bench")
        self.inspector.finish(
            {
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
        )

    def frame_png(self) -> bytes:
        image = render_camera(self.model, self.data, camera="bench", height=480, width=640)
        return _png_bytes(image)

    def state(self) -> dict:
        panel = self.inspector.panel(self.model, self.data)
        panel["controls"] = {
            "lead_in": self.lead_in,
            "pose_noise_m": self.noise,
        }
        return panel


BENCH = Bench()

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Vial bench inspector</title>
  <style>
    body { margin: 0; font-family: sans-serif; background: #f4f6f7; color: #1d2428; }
    header { padding: 16px 20px; background: #ffffff; border-bottom: 1px solid #d7dee3; }
    h1 { margin: 0 0 6px; font-size: 22px; }
    main { display: grid; grid-template-columns: 680px 1fr; gap: 16px; padding: 16px; }
    img { width: 640px; background: #ddd; border: 1px solid #cfd6db; }
    .row { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
    button { border: 1px solid #b7c2c9; background: #fff; padding: 8px 10px; cursor: pointer; }
    button.on { background: #1f4f46; color: #fff; border-color: #1f4f46; }
    section { background: #fff; border: 1px solid #d7dee3; padding: 12px; margin-bottom: 10px; }
    h2 { margin: 0 0 8px; font-size: 16px; }
    pre { margin: 0; white-space: pre-wrap; font-size: 13px; }
  </style>
</head>
<body>
  <header>
    <h1>Vial bench inspector</h1>
    <div>Toggle contact trust, the success check, the failure stage, and the sim-to-real path.</div>
  </header>
  <main>
    <div>
      <img id="frame" src="/frame.png" alt="Bench scene"/>
      <div class="row">
        <button data-toggle="contact">Contact</button>
        <button data-toggle="success">Success check</button>
        <button data-toggle="label">Failure label</button>
        <button data-toggle="sim2real">Sim to real</button>
      </div>
      <div class="row">
        <button data-action="pick">Run pick</button>
        <button data-action="fixture">Lead-in holder</button>
        <button data-action="noise">2 mm pose noise</button>
        <button data-action="randomize">Randomize and pick</button>
        <button data-action="reset">Reset</button>
      </div>
    </div>
    <div>
      <section id="contact"><h2>Contact</h2><pre></pre></section>
      <section id="success"><h2>Success check</h2><pre></pre></section>
      <section id="label"><h2>Failure label</h2><pre></pre></section>
      <section id="sim2real"><h2>Sim to real</h2><pre></pre></section>
    </div>
  </main>
  <script>
    async function refresh() {
      const state = await (await fetch('/state')).json();
      document.getElementById('frame').src = '/frame.png?t=' + Date.now();
      for (const name of ['contact', 'success', 'label', 'sim2real']) {
        const section = document.getElementById(name);
        const visible = state[name].visible;
        section.style.display = visible ? 'block' : 'none';
        section.querySelector('pre').textContent = JSON.stringify(state[name], null, 2);
        const button = document.querySelector('[data-toggle="' + name + '"]');
        button.classList.toggle('on', visible);
      }
    }
    document.querySelectorAll('[data-toggle]').forEach(button => {
      button.onclick = async () => {
        await fetch('/toggle/' + button.dataset.toggle, {method: 'POST'});
        refresh();
      };
    });
    document.querySelectorAll('[data-action]').forEach(button => {
      button.onclick = async () => {
        button.disabled = true;
        await fetch('/action/' + button.dataset.action, {method: 'POST'});
        button.disabled = false;
        refresh();
      };
    });
    refresh();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif path == "/state":
            self._send(200, json.dumps(BENCH.state()).encode(), "application/json")
        elif path == "/frame.png":
            self._send(200, BENCH.frame_png(), "image/png")
        else:
            self._send(404, b"missing", "text/plain")

    def do_POST(self):
        path = urlparse(self.path).path
        if path.startswith("/toggle/"):
            BENCH.inspector.toggle(path.split("/", 2)[2])
        elif path == "/action/pick":
            BENCH.run_pick()
        elif path == "/action/randomize":
            BENCH.run_pick(randomize=True)
        elif path == "/action/reset":
            BENCH.reset()
        elif path == "/action/noise":
            BENCH.noise = 0.0 if BENCH.noise else 0.002
        elif path == "/action/fixture":
            BENCH.lead_in = not BENCH.lead_in
            BENCH.reload()
        else:
            self._send(404, b"missing", "text/plain")
            return
        self._send(200, json.dumps(BENCH.state()).encode(), "application/json")

    def log_message(self, format, *args):
        return

    def _send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _png_bytes(image: np.ndarray) -> bytes:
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
    return png


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"inspector: http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
