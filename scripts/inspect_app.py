"""Open a browser inspector for the bench scene.

    python scripts/inspect_app.py
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import mujoco
import numpy as np

from vial_bench.checks import MAX_PENETRATION
from vial_bench.inspect import Inspector
from vial_bench.pick import run_pick
from vial_bench.randomize import apply_randomization, restore_random, snapshot_random
from vial_bench.render import make_renderer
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
        self.lock = threading.Lock()
        self.playing = False
        self.local = threading.local()
        self.reload()

    def reload(self) -> None:
        renderer = getattr(self.local, "renderer", None)
        if renderer is not None:
            renderer.close()
            self.local.renderer = None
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

    def start_pick_and_place(self, randomize: bool = False) -> bool:
        with self.lock:
            if self.playing:
                return False
            self.playing = True
            self.inspector.last_guard = None
        thread = threading.Thread(
            target=self._run_pick_and_place,
            args=(randomize,),
            daemon=True,
        )
        thread.start()
        return True

    def _run_pick_and_place(self, randomize: bool) -> None:
        try:
            self.run_pick(randomize=randomize, realtime=True)
        finally:
            with self.lock:
                self.playing = False

    def run_pick(self, randomize: bool = False, realtime: bool = False) -> None:
        delay = 0.0
        if randomize:
            restore_random(self.model, self.saved)
            draw = apply_randomization(self.model, self.rng)
            delay = draw["actuator_delay_s"]
        deepest = 0.0
        deepest_pair = ("", "")
        wall_start = time.perf_counter()
        sim_start = None

        def on_step(model, data):
            nonlocal deepest, deepest_pair, sim_start
            if sim_start is None:
                sim_start = float(data.time)
            with self.lock:
                for index in range(data.ncon):
                    contact = data.contact[index]
                    if contact.dist < deepest:
                        deepest = float(contact.dist)
                        deepest_pair = (
                            mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom1) or "",
                            mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, contact.geom2) or "",
                        )
                self.inspector.note_contacts(model, data)
            if realtime:
                delay_s = wall_start + (float(data.time) - sim_start) - time.perf_counter()
                if delay_s > 0:
                    time.sleep(delay_s)

        original_step = mujoco.mj_step

        def locked_step(model, data, *args, **kwargs):
            with self.lock:
                original_step(model, data, *args, **kwargs)

        mujoco.mj_step = locked_step
        try:
            result = run_pick(
                self.model,
                self.data,
                actuator_delay_s=delay,
                pose_noise_m=self.noise,
                rng=self.rng,
                on_step=on_step,
            )
        finally:
            mujoco.mj_step = original_step
        flags = []
        if deepest < -MAX_PENETRATION:
            flags.append("penetration")
        if result.vial_pos[2] < -0.001:
            flags.append("below_bench")
        with self.lock:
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
        renderer = getattr(self.local, "renderer", None)
        model_id = id(self.model)
        if renderer is None or getattr(self.local, "model_id", None) != model_id:
            if renderer is not None:
                renderer.close()
            renderer = make_renderer(self.model, height=480, width=640)
            self.local.renderer = renderer
            self.local.model_id = model_id
        with self.lock:
            renderer.update_scene(self.data, camera="bench")
            image = renderer.render().copy()
        return _png_bytes(image)

    def state(self) -> dict:
        with self.lock:
            panel = self.inspector.panel(self.model, self.data)
            panel["controls"] = {
                "lead_in": self.lead_in,
                "pose_noise_m": self.noise,
                "playing": self.playing,
            }
            return panel


BENCH = Bench()

PAGE = """<!doctype html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8"/>
  <script>
    const savedTheme = localStorage.getItem('vial-bench-theme');
    const preferredTheme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    document.documentElement.dataset.theme = savedTheme || preferredTheme;
  </script>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Vial bench inspector</title>
  <style>
    :root, html[data-theme="light"] {
      --ink: #1d1f26;
      --muted: #5c5e66;
      --far: #9a9892;
      --line: #d4d0c8;
      --paper: #edeae6;
      --card: #edeae6;
      --brand: #ff5a1f;
      --brand-ink: #1d1f26;
      --alert: #b3261e;
      --frame: #e4e0da;
      --button: transparent;
      --meter: #d4d0c8;
      --wash: #1d1f260a;
    }
    html[data-theme="dark"] {
      --ink: #f5f3f0;
      --muted: #b7b4ae;
      --far: #7d7a74;
      --line: #3b3d45;
      --paper: #1d1f26;
      --card: #1d1f26;
      --brand: #ff5a1f;
      --brand-ink: #1d1f26;
      --alert: #ff8a7a;
      --frame: #2a2c33;
      --button: transparent;
      --meter: #3b3d45;
      --wash: #f5f3f00d;
    }
    * { box-sizing: border-box; }
    html, body { max-width: 100%; }
    body {
      margin: 0;
      color: var(--ink);
      background: var(--paper);
      font-family: "Avenir Next", "Segoe UI", Helvetica, Arial, sans-serif;
      font-size: 15px;
      line-height: 1.45;
      letter-spacing: -0.01em;
      -webkit-font-smoothing: antialiased;
    }
    .topbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 18px 32px 14px;
      border-bottom: 1px solid var(--line);
    }
    .wordmark {
      margin: 0;
      font-family: ui-monospace, "SF Mono", Menlo, monospace;
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }
    #theme-toggle {
      width: 36px;
      height: 36px;
      padding: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    #theme-toggle svg { width: 16px; height: 16px; display: block; }
    header {
      display: flex;
      justify-content: space-between;
      gap: 24px;
      align-items: flex-end;
      padding: 28px 32px 24px;
    }
    h1 {
      margin: 0;
      font-family: "Iowan Old Style", Palatino, "Palatino Linotype", Georgia, serif;
      font-size: 40px;
      font-weight: 400;
      letter-spacing: -0.02em;
      line-height: 1.05;
    }
    .lede { margin: 10px 0 0; max-width: 38rem; color: var(--muted); }
    .status {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      justify-content: flex-end;
      color: var(--muted);
      font-family: ui-monospace, "SF Mono", Menlo, monospace;
      font-size: 11px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .status strong { color: var(--ink); font-weight: 500; }
    main {
      display: grid;
      grid-template-columns: minmax(0, 680px) minmax(0, 1fr);
      gap: 32px;
      align-items: start;
      padding: 0 32px 48px;
    }
    .scene, .side, .panel { min-width: 0; }
    .scene, .panel {
      background: var(--card);
      border-top: 1px solid var(--line);
    }
    .scene { padding: 16px 0 0; }
    .frame-wrap {
      position: relative;
      overflow: hidden;
      background: var(--frame);
      border: 1px solid var(--brand);
    }
    .frame-wrap::before,
    .frame-wrap::after {
      content: "";
      position: absolute;
      width: 10px;
      height: 10px;
      border: 2px solid var(--brand);
      z-index: 1;
      pointer-events: none;
    }
    .frame-wrap::before { top: -1px; left: -1px; border-right: 0; border-bottom: 0; }
    .frame-wrap::after { right: -1px; bottom: -1px; border-left: 0; border-top: 0; }
    img { display: block; width: 100%; height: auto; }
    .busy {
      display: none;
      position: absolute;
      left: 12px;
      bottom: 12px;
      padding: 6px 10px;
      background: var(--paper);
      color: var(--ink);
      border: 1px solid var(--line);
      font-family: ui-monospace, "SF Mono", Menlo, monospace;
      font-size: 11px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .busy.on { display: block; }
    .toolbar, .toggles { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; max-width: 100%; }
    button {
      border: 1px solid var(--ink);
      background: var(--button);
      color: var(--ink);
      border-radius: 3px;
      padding: 8px 14px;
      font: inherit;
      letter-spacing: inherit;
      cursor: pointer;
    }
    button:hover { background: var(--wash); }
    button:disabled { color: var(--muted); border-color: var(--far); cursor: wait; }
    button.on {
      background: var(--ink);
      border-color: var(--ink);
      color: var(--paper);
    }
    button.primary {
      background: var(--brand);
      border-color: var(--brand);
      color: var(--brand-ink);
    }
    .side {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 22px 28px;
      align-content: start;
      align-items: start;
    }
    .panel { padding: 14px 0 0; }
    .panel-head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 12px;
    }
    h2 {
      margin: 0;
      font-family: ui-monospace, "SF Mono", Menlo, monospace;
      font-size: 12px;
      font-weight: 500;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }
    .pill {
      color: var(--muted);
      font-family: ui-monospace, "SF Mono", Menlo, monospace;
      font-size: 11px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .pill.pass { color: var(--ink); }
    .pill.fail { color: var(--alert); }
    .pill.wait { color: var(--muted); }
    .meter {
      height: 3px;
      background: var(--meter);
      overflow: hidden;
      margin: 0 0 12px;
    }
    .meter span { display: block; height: 100%; background: var(--brand); }
    .meter.bad span { background: var(--alert); }
    dl { margin: 0; display: grid; gap: 8px; }
    .row {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--line);
      font-size: 14px;
    }
    .row:last-child { border-bottom: 0; padding-bottom: 0; }
    dt { color: var(--muted); }
    dd { margin: 0; text-align: right; }
    .checks { display: grid; gap: 0; }
    .check {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid var(--line);
      font-size: 14px;
    }
    .check:last-child { border-bottom: 0; }
    .check b { font-weight: 500; }
    .note { margin: 10px 0 0; color: var(--muted); font-size: 13px; }
    @media (max-width: 980px) {
      .topbar, header, main { padding-left: 16px; padding-right: 16px; }
      header { flex-direction: column; align-items: flex-start; }
      h1 { font-size: 32px; }
      .status { justify-content: flex-start; }
      main { grid-template-columns: minmax(0, 1fr); }
      .side { grid-template-columns: minmax(0, 1fr); }
      button { max-width: 100%; }
    }
  </style>
</head>
<body>
  <div class="topbar">
    <p class="wordmark">Labware bench</p>
    <button type="button" id="theme-toggle" aria-label="Switch to dark mode"></button>
  </div>
  <header>
    <div>
      <h1>Vial bench inspector</h1>
      <p class="lede">Watch the pick-and-place, then read whether the seat is real contact, which check failed, and which stage broke.</p>
    </div>
    <div class="status">
      <div>Holder <strong id="holder-mode">open cup</strong></div>
      <div>Pose noise <strong id="noise-mode">off</strong></div>
      <div>Last result <strong id="last-result">not run</strong></div>
    </div>
  </header>
  <main>
    <section class="scene">
      <div class="frame-wrap">
        <img id="frame" src="/frame.png" alt="Bench scene"/>
        <div class="busy" id="busy">Pick-and-place in progress</div>
      </div>
      <div class="toggles">
        <button data-toggle="contact">Contact</button>
        <button data-toggle="success">Success check</button>
        <button data-toggle="label">Failure label</button>
        <button data-toggle="sim2real">Sim to real</button>
      </div>
      <div class="toolbar">
        <button class="primary" data-action="pick">Start pick-and-place</button>
        <button data-action="fixture">Lead-in holder</button>
        <button data-action="noise">2 mm pose noise</button>
        <button data-action="randomize">Randomize and start pick-and-place</button>
        <button data-action="reset">Reset</button>
      </div>
    </section>
    <div class="side">
      <section class="panel" id="contact">
        <div class="panel-head"><h2>Contact</h2><span class="pill wait" id="contact-pill">waiting</span></div>
        <div class="meter" id="contact-meter"><span></span></div>
        <dl>
          <div class="row"><dt>Deepest contact</dt><dd id="contact-depth">waiting</dd></div>
          <div class="row"><dt>Deepest pair</dt><dd id="contact-pair">waiting</dd></div>
          <div class="row"><dt>Flags</dt><dd id="contact-flags">waiting</dd></div>
        </dl>
        <p class="note">Trustworthy means the deepest touch stays within 1.5 mm and the vial stays above the bench.</p>
      </section>
      <section class="panel" id="success">
        <div class="panel-head"><h2>Success check</h2><span class="pill wait" id="success-pill">waiting</span></div>
        <div class="checks">
          <div class="check"><span>In the hole</span><b id="check-hole">—</b></div>
          <div class="check"><span>Upright</span><b id="check-upright">—</b></div>
          <div class="check"><span>Released</span><b id="check-released">—</b></div>
        </div>
        <p class="note">A seat needs the hole, an upright vial, and a clear gripper.</p>
      </section>
      <section class="panel" id="label">
        <div class="panel-head"><h2>Failure label</h2><span class="pill wait" id="label-pill">waiting</span></div>
        <dl>
          <div class="row"><dt>Label</dt><dd id="label-name">not run</dd></div>
          <div class="row"><dt>Stage</dt><dd id="label-stage">—</dd></div>
          <div class="row"><dt>Reason</dt><dd id="label-reason">—</dd></div>
        </dl>
        <p class="note">The stage is grasp, lift, carry, place, release, recover, or done.</p>
      </section>
      <section class="panel" id="sim2real">
        <div class="panel-head"><h2>Sim to real</h2><span class="pill wait" id="sim-pill">waiting</span></div>
        <dl>
          <div class="row"><dt>Status</dt><dd id="sim-status">—</dd></div>
          <div class="row"><dt>Same seat check</dt><dd id="sim-check">—</dd></div>
          <div class="row"><dt>Sensor agrees</dt><dd id="sim-sensor">—</dd></div>
          <div class="row"><dt>Real attempts</dt><dd id="sim-real">—</dd></div>
        </dl>
        <p class="note" id="sim-note">The real SO-101 comparison uses this same seat check.</p>
      </section>
    </div>
  </main>
  <script>
    const yesNo = value => value ? 'yes' : 'no';
    const title = value => value ? value.replaceAll('_', ' ') : '—';
    const pairName = names => {
      const shown = (names || []).filter(Boolean).map(title);
      return shown.length ? shown.join(' / ') : 'none';
    };

    function setPill(id, kind, text) {
      const pill = document.getElementById(id);
      pill.className = 'pill ' + kind;
      pill.textContent = text;
    }

    function depthMm(meters) {
      return Math.abs(Number(meters) || 0) * 1000;
    }

    function loadFrame() {
      const frame = document.getElementById('frame');
      return new Promise(resolve => {
        frame.onload = () => resolve();
        frame.onerror = () => resolve();
        frame.src = '/frame.png?t=' + Date.now();
      });
    }

    const sunIcon = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="3.1" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M8 1.2v1.6M8 13.2v1.6M1.2 8h1.6M13.2 8h1.6M3.1 3.1l1.1 1.1M11.8 11.8l1.1 1.1M12.9 3.1l-1.1 1.1M4.2 11.8l-1.1 1.1" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>';
    const moonIcon = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10.6 2.2A5.8 5.8 0 1 0 13.8 11 4.6 4.6 0 0 1 10.6 2.2Z" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/></svg>';

    function applyTheme(theme) {
      document.documentElement.dataset.theme = theme;
      localStorage.setItem('vial-bench-theme', theme);
      const button = document.getElementById('theme-toggle');
      button.innerHTML = theme === 'dark' ? moonIcon : sunIcon;
      button.setAttribute('aria-label', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    }

    function paint(state) {
      document.getElementById('holder-mode').textContent = state.controls.lead_in ? 'lead-in' : 'open cup';
      document.getElementById('noise-mode').textContent = state.controls.pose_noise_m ? '2 mm' : 'off';
      document.getElementById('last-result').textContent = state.controls.playing ? 'in progress' : (state.label.ran ? state.label.label : 'not run');

      for (const name of ['contact', 'success', 'label', 'sim2real']) {
        document.getElementById(name).style.display = state[name].visible ? 'block' : 'none';
        document.querySelector('[data-toggle="' + name + '"]').classList.toggle('on', state[name].visible);
      }
      document.querySelector('[data-action="fixture"]').classList.toggle('on', state.controls.lead_in);
      document.querySelector('[data-action="noise"]').classList.toggle('on', Boolean(state.controls.pose_noise_m));

      const depth = depthMm(state.contact.deepest_penetration_m);
      document.getElementById('contact-depth').textContent = depth.toFixed(2) + ' mm';
      document.getElementById('contact-pair').textContent = pairName(state.contact.deepest_pair);
      document.getElementById('contact-flags').textContent = state.contact.flags.length ? state.contact.flags.join(', ') : 'none';
      const meter = document.getElementById('contact-meter');
      meter.classList.toggle('bad', !state.contact.trustworthy);
      meter.querySelector('span').style.width = Math.min(100, depth / 1.5 * 100) + '%';
      setPill('contact-pill', state.contact.trustworthy ? 'pass' : 'fail', state.contact.trustworthy ? 'trustworthy' : 'check contact');

      document.getElementById('check-hole').textContent = yesNo(state.success.in_hole);
      document.getElementById('check-upright').textContent = yesNo(state.success.upright);
      document.getElementById('check-released').textContent = yesNo(state.success.released);
      setPill('success-pill', state.success.seated ? 'pass' : 'fail', state.success.seated ? 'seated' : 'not seated');

      document.getElementById('label-name').textContent = state.label.ran ? state.label.label : 'not run';
      document.getElementById('label-stage').textContent = state.label.ran ? state.label.stage : '—';
      document.getElementById('label-reason').textContent = state.label.ran ? (state.label.reason || '—') : '—';
      setPill(
        'label-pill',
        !state.label.ran ? 'wait' : (state.label.label === 'seated' ? 'pass' : 'fail'),
        !state.label.ran ? 'waiting' : state.label.label
      );

      const sim = state.sim2real;
      document.getElementById('sim-status').textContent = title(sim.status);
      document.getElementById('sim-check').textContent = yesNo(sim.same_success_check);
      document.getElementById('sim-sensor').textContent = yesNo(sim.observations.success_agrees);
      document.getElementById('sim-real').textContent = String(sim.real_attempts);
      document.getElementById('sim-note').textContent = sim.note || 'The real SO-101 comparison uses this same seat check.';
      setPill('sim-pill', sim.real_attempts ? 'pass' : 'wait', sim.real_attempts ? 'compared' : 'waiting for real runs');
    }

    async function refresh() {
      try {
        const [state] = await Promise.all([
          fetch('/state').then(response => {
            if (!response.ok) throw new Error('state');
            return response.json();
          }),
          loadFrame(),
        ]);
        paint(state);
        return state;
      } catch (error) {
        return null;
      }
    }

    async function watchPickAndPlace() {
      const busy = document.getElementById('busy');
      busy.classList.add('on');
      document.querySelectorAll('button').forEach(item => item.disabled = true);
      document.getElementById('theme-toggle').disabled = false;
      try {
        while (true) {
          const state = await refresh();
          if (state && !state.controls.playing) break;
          await new Promise(resolve => setTimeout(resolve, 70));
        }
      } finally {
        busy.classList.remove('on');
        document.querySelectorAll('button').forEach(item => item.disabled = false);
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
        const motion = button.dataset.action === 'pick' || button.dataset.action === 'randomize';
        document.querySelectorAll('button').forEach(item => item.disabled = true);
        document.getElementById('theme-toggle').disabled = false;
        try {
          await fetch('/action/' + button.dataset.action, {method: 'POST'});
          if (motion) {
            document.getElementById('busy').textContent = button.dataset.action === 'randomize'
              ? 'Randomized pick-and-place in progress'
              : 'Pick-and-place in progress';
            await watchPickAndPlace();
          } else {
            await refresh();
          }
        } finally {
          document.getElementById('busy').classList.remove('on');
          document.querySelectorAll('button').forEach(item => item.disabled = false);
        }
      };
    });
    document.getElementById('theme-toggle').onclick = () => {
      applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
    };
    applyTheme(document.documentElement.dataset.theme);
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
            BENCH.start_pick_and_place()
        elif path == "/action/randomize":
            BENCH.start_pick_and_place(randomize=True)
        elif BENCH.playing:
            self._send(409, json.dumps(BENCH.state()).encode(), "application/json")
            return
        elif path == "/action/reset":
            BENCH.lead_in = False
            BENCH.noise = 0.0
            BENCH.reload()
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
