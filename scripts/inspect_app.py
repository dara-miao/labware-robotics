"""Open a browser inspector for the bench scene.

    python scripts/inspect_app.py
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import mujoco
import numpy as np

from vial_bench.checks import ContactAudit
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
        self.randomized = False
        self.delay = 0.0
        self.inspector = Inspector()
        self.rng = np.random.default_rng(3)
        self.lock = threading.Lock()
        self.playing = False
        self.paused = False
        self.frame_lock = threading.Lock()
        self.frame_bytes = b""
        self.reload()
        threading.Thread(target=self._publish_frames, daemon=True).start()

    def reload(self) -> None:
        self.model = load_model(lead_in=self.lead_in)
        self.data = mujoco.MjData(self.model)
        self.saved = snapshot_random(self.model)
        self.reset()

    def rewind(self) -> None:
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        self.data.ctrl[:] = self.data.qpos[: self.model.nu]
        mujoco.mj_forward(self.model, self.data)
        self.inspector.reset_audit(self.model)
        self.inspector.note_contacts(self.model, self.data)
        self.paused = False

    def reset(self) -> None:
        restore_random(self.model, self.saved)
        self.rewind()
        self.randomized = False
        self.delay = 0.0

    def start_pick_and_place(self) -> bool:
        with self.lock:
            if self.playing:
                return False
            self.rewind()
            self.playing = True
            self.paused = False
        thread = threading.Thread(
            target=self._run_pick_and_place,
            daemon=True,
        )
        thread.start()
        return True

    def set_paused(self, paused: bool) -> None:
        with self.lock:
            if self.playing:
                self.paused = paused

    def randomize_scene(self) -> None:
        restore_random(self.model, self.saved)
        draw = apply_randomization(self.model, self.rng)
        self.delay = float(draw["actuator_delay_s"])
        self.randomized = True
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        self.data.ctrl[:] = self.data.qpos[: self.model.nu]
        mujoco.mj_forward(self.model, self.data)
        self.inspector.reset_audit(self.model)
        self.inspector.note_contacts(self.model, self.data)

    def set_noise(self, noise_m: float) -> None:
        self.noise = min(0.005, max(0.0, round(noise_m, 3)))

    def _run_pick_and_place(self) -> None:
        try:
            self.run_pick(realtime=True)
        finally:
            with self.lock:
                self.playing = False
                self.paused = False

    def run_pick(self, realtime: bool = False) -> None:
        delay = self.delay if self.randomized else 0.0
        audit = ContactAudit(self.model)
        wall_start = time.perf_counter()
        sim_start = None
        paused_total = 0.0

        def on_step(model, data):
            nonlocal sim_start, paused_total
            pause_started = None
            while True:
                with self.lock:
                    paused = self.paused
                if not paused:
                    break
                if pause_started is None:
                    pause_started = time.perf_counter()
                time.sleep(0.04)
            if pause_started is not None:
                paused_total += time.perf_counter() - pause_started
            if sim_start is None:
                sim_start = float(data.time)
            with self.lock:
                audit(model, data)
                self.inspector.note_contacts(model, data)
            if realtime:
                delay_s = wall_start + paused_total + (float(data.time) - sim_start) - time.perf_counter()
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
        reading = audit.snapshot(float(result.vial_pos[2]))
        with self.lock:
            self.inspector.finish(
                {
                    "label": result.label,
                    "stage": result.stage,
                    "seated": result.seated,
                    "reason": result.reason,
                    "success": result.success,
                    "trustworthy": reading["trustworthy"],
                    "flags": reading["flags"],
                    "deepest_penetration_m": reading["deepest_penetration_m"],
                    "deepest_pair": reading["deepest_pair"],
                    "peak_force_n": reading["peak_force_n"],
                    "energy_gain": reading["energy_gain"],
                }
            )

    def frame_png(self) -> bytes:
        with self.frame_lock:
            cached = self.frame_bytes
        if cached:
            return cached
        return self._render_png()

    def _render_png(self) -> bytes:
        renderer = make_renderer(self.model, height=480, width=640)
        try:
            with self.lock:
                renderer.update_scene(self.data, camera="bench")
                image = renderer.render().copy()
        finally:
            renderer.close()
        return _png_bytes(image)

    def _publish_frames(self) -> None:
        renderer = None
        model_id = None
        scratch = None
        while True:
            with self.lock:
                model = self.model
                playing = self.playing and not self.paused
                if scratch is None or id(model) != model_id:
                    scratch = mujoco.MjData(model)
                    model_id = id(model)
                    renew = True
                else:
                    renew = False
                mujoco.mj_copyData(scratch, model, self.data)
            if renderer is None or renew:
                if renderer is not None:
                    renderer.close()
                renderer = make_renderer(model, height=480, width=640)
            renderer.update_scene(scratch, camera="bench")
            png = _png_bytes(renderer.render())
            with self.frame_lock:
                self.frame_bytes = png
            if not playing:
                time.sleep(0.12)

    def state(self) -> dict:
        with self.lock:
            panel = self.inspector.panel(self.model, self.data)
            panel["controls"] = {
                "lead_in": self.lead_in,
                "pose_noise_m": self.noise,
                "randomized": self.randomized,
                "playing": self.playing,
                "paused": self.paused,
            }
            return panel


# Built in main(), so importing this file does not start the renderer.
BENCH: Bench | None = None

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
      font-family: "Avenir Next", Avenir, "Segoe UI", Helvetica, Arial, sans-serif;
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
      font-size: 13px;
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
      font-size: 36px;
      font-weight: 500;
      letter-spacing: -0.03em;
      line-height: 1.05;
    }
    .lede { margin: 10px 0 0; max-width: 40rem; color: var(--muted); }
    .about { margin: 8px 0 0; max-width: 40rem; color: var(--muted); }
    .status {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      justify-content: flex-end;
      color: var(--muted);
      font-size: 12px;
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
      font-size: 12px;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .busy.on { display: block; }
    .toolbar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 14px; max-width: 100%; }
    .stepper {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--ink);
      border-radius: 3px;
      padding: 4px 8px;
    }
    .stepper button { min-width: 32px; padding: 4px 8px; }
    .stepper strong { min-width: 3.2rem; text-align: center; font-weight: 500; }
    #run-toggle {
      width: 42px;
      height: 42px;
      padding: 0;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    #run-toggle svg { width: 16px; height: 16px; display: block; }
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
      font-size: 13px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }
    .pill {
      color: var(--muted);
      font-size: 12px;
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
      <p class="lede">Play runs the pick. An SO-101 arm picks up a capped 4 mL vial from a rack, carries it, and seats it in a holder.</p>
      <p class="about">The panels check whether the seat is real contact, which check failed, and which stage broke.</p>
    </div>
    <div class="status">
      <div>Holder <strong id="holder-mode">straight nest</strong></div>
      <div>Pose error <strong id="noise-mode">0 mm</strong></div>
      <div>Scene <strong id="scene-mode">nominal</strong></div>
      <div>Last result <strong id="last-result">not run</strong></div>
    </div>
  </header>
  <main>
    <section class="scene">
      <div class="frame-wrap">
        <img id="frame" src="/frame.png" alt="Bench scene"/>
        <div class="busy" id="busy">Pick-and-place in progress</div>
      </div>
      <div class="toolbar">
        <button class="primary" type="button" id="run-toggle" aria-label="Start pick-and-place"></button>
        <button data-action="fixture">Funnel nest</button>
        <div class="stepper" aria-label="Pose error">
          <span>Pose error</span>
          <button type="button" data-action="noise-down" aria-label="Decrease pose error">−</button>
          <strong id="noise-value">0 mm</strong>
          <button type="button" data-action="noise-up" aria-label="Increase pose error">+</button>
        </div>
        <button data-action="randomize">Randomize</button>
        <button data-action="reset">Reset</button>
      </div>
    </section>
    <div class="side">
      <section class="panel" id="contact">
        <div class="panel-head"><h2>Contact</h2><span class="pill wait" id="contact-pill">waiting</span></div>
        <div class="meter" id="contact-meter"><span></span></div>
        <dl>
          <div class="row"><dt>Deepest contact</dt><dd id="contact-depth">waiting</dd></div>
          <div class="row"><dt>Deepest pair in the run</dt><dd id="contact-pair">waiting</dd></div>
          <div class="row"><dt>Peak vial force</dt><dd id="contact-force">waiting</dd></div>
          <div class="row"><dt>Flags</dt><dd id="contact-flags">waiting</dd></div>
        </dl>
        <p class="note">Trustworthy means the deepest touch stays within 1.5 mm, the vial force stays within 20 N, the vial does not gain energy after release, and the vial stays above the bench.</p>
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
        <p class="note" id="sim-note">No real SO-101 runs have been recorded yet.</p>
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
    const playIcon = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4.2 2.6v10.8L13.2 8 4.2 2.6Z" fill="currentColor"/></svg>';
    const pauseIcon = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 3h2.6v10H4V3Zm5.4 0H12v10H9.4V3Z" fill="currentColor"/></svg>';

    function paintRunButton(state) {
      const button = document.getElementById('run-toggle');
      const playing = Boolean(state && state.controls.playing);
      const paused = Boolean(state && state.controls.paused);
      button.innerHTML = playing && !paused ? pauseIcon : playIcon;
      button.setAttribute('aria-label', playing && !paused ? 'Pause pick-and-place' : 'Start pick-and-place');
    }

    function applyTheme(theme) {
      document.documentElement.dataset.theme = theme;
      localStorage.setItem('vial-bench-theme', theme);
      const button = document.getElementById('theme-toggle');
      button.innerHTML = theme === 'dark' ? moonIcon : sunIcon;
      button.setAttribute('aria-label', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    }

    function paint(state) {
      const noiseMm = Math.round((state.controls.pose_noise_m || 0) * 1000);
      document.getElementById('holder-mode').textContent = state.controls.lead_in ? 'funnel nest' : 'straight nest';
      document.getElementById('noise-mode').textContent = noiseMm + ' mm';
      document.getElementById('noise-value').textContent = noiseMm + ' mm';
      document.getElementById('scene-mode').textContent = state.controls.randomized ? 'randomized' : 'nominal';
      document.getElementById('last-result').textContent = state.controls.playing
        ? (state.controls.paused ? 'paused' : 'in progress')
        : (state.label.ran ? state.label.label : 'not run');
      document.querySelector('[data-action="fixture"]').classList.toggle('on', state.controls.lead_in);
      document.querySelector('[data-action="randomize"]').classList.toggle('on', state.controls.randomized);
      paintRunButton(state);

      const depth = depthMm(state.contact.deepest_penetration_m);
      document.getElementById('contact-depth').textContent = depth.toFixed(2) + ' mm';
      document.getElementById('contact-pair').textContent = pairName(state.contact.deepest_pair);
      document.getElementById('contact-force').textContent = Number(state.contact.peak_force_n || 0).toFixed(2) + ' N';
      document.getElementById('contact-flags').textContent = state.contact.flags.length ? state.contact.flags.join(', ') : 'none';
      const meter = document.getElementById('contact-meter');
      meter.classList.toggle('bad', !state.contact.trustworthy);
      meter.querySelector('span').style.width = Math.min(100, depth / 1.5 * 100) + '%';
      setPill('contact-pill', state.contact.trustworthy ? 'pass' : 'fail', state.contact.trustworthy ? 'trustworthy' : 'check contact');

      document.getElementById('check-hole').textContent = yesNo(state.success.in_hole);
      document.getElementById('check-upright').textContent = yesNo(state.success.upright);
      document.getElementById('check-released').textContent = state.label.ran
        ? yesNo(state.success.released)
        : '—';
      setPill('success-pill', state.success.seated ? 'pass' : 'fail', state.success.seated ? 'seated' : 'not seated');

      const busy = document.getElementById('busy');
      if (state.controls.playing) {
        busy.classList.add('on');
        busy.textContent = state.controls.paused ? 'Pick-and-place paused' : 'Pick-and-place in progress';
      } else {
        busy.classList.remove('on');
      }

      if (state.label.ran) {
        document.getElementById('label-name').textContent = state.label.label;
        document.getElementById('label-stage').textContent = state.label.stage;
        document.getElementById('label-reason').textContent = state.label.reason || '—';
        setPill('label-pill', state.label.label === 'seated' ? 'pass' : 'fail', state.label.label);
      } else {
        document.getElementById('label-name').textContent = 'not run';
        document.getElementById('label-stage').textContent = '—';
        document.getElementById('label-reason').textContent = '—';
        setPill('label-pill', 'wait', 'not run');
      }

      const sim = state.sim2real;
      if (sim.real_attempts) {
        document.getElementById('sim-status').textContent = title(sim.status);
        document.getElementById('sim-check').textContent = yesNo(sim.same_success_check);
        document.getElementById('sim-sensor').textContent = yesNo(sim.observations.success_agrees);
        document.getElementById('sim-real').textContent = String(sim.real_attempts);
        document.getElementById('sim-note').textContent = sim.note || 'The real SO-101 comparison uses this same seat check.';
        setPill('sim-pill', 'pass', 'compared');
      } else {
        document.getElementById('sim-status').textContent = 'waiting for real runs';
        document.getElementById('sim-check').textContent = yesNo(sim.same_success_check);
        document.getElementById('sim-sensor').textContent = yesNo(sim.observations.success_agrees);
        document.getElementById('sim-real').textContent = '0';
        document.getElementById('sim-note').textContent = 'No real SO-101 runs have been recorded yet.';
        setPill('sim-pill', 'wait', 'waiting');
      }
    }

    let refreshChain = Promise.resolve();
    let framePump = false;

    function refresh() {
      const run = refreshChain.then(refreshNow, refreshNow);
      refreshChain = run.catch(() => null);
      return run;
    }

    async function refreshNow() {
      try {
        const state = await fetch('/state').then(response => {
          if (!response.ok) throw new Error('state');
          return response.json();
        });
        paint(state);
        return state;
      } catch (error) {
        return null;
      }
    }

    async function pumpFrames() {
      if (framePump) return;
      framePump = true;
      try {
        while (true) {
          await loadFrame();
          const playing = document.getElementById('busy').classList.contains('on');
          await new Promise(resolve => setTimeout(resolve, playing ? 16 : 180));
        }
      } finally {
        framePump = false;
      }
    }

    function setBusyControls(playing) {
      document.querySelectorAll('button').forEach(item => {
        if (item.id === 'theme-toggle' || item.id === 'run-toggle') return;
        item.disabled = playing;
      });
    }

    let watching = false;

    async function watchPickAndPlace() {
      if (watching) return;
      watching = true;
      setBusyControls(true);
      try {
        while (true) {
          const state = await refresh();
          if (state && !state.controls.playing) break;
          await new Promise(resolve => setTimeout(resolve, 50));
        }
      } finally {
        watching = false;
        setBusyControls(false);
        refresh();
      }
    }

    document.getElementById('run-toggle').onclick = async () => {
      const state = await fetch('/state').then(response => response.json());
      if (state.controls.playing) {
        await fetch(state.controls.paused ? '/action/resume' : '/action/pause', {method: 'POST'});
        await refresh();
        if (!watching) watchPickAndPlace();
        return;
      }
      await fetch('/action/pick', {method: 'POST'});
      await watchPickAndPlace();
    };
    document.querySelectorAll('[data-action]').forEach(button => {
      button.onclick = async () => {
        setBusyControls(true);
        try {
          await fetch('/action/' + button.dataset.action, {method: 'POST'});
          await refresh();
        } finally {
          setBusyControls(false);
        }
      };
    });
    document.getElementById('theme-toggle').onclick = () => {
      applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
    };
    applyTheme(document.documentElement.dataset.theme);
    paintRunButton(null);
    refresh();
    pumpFrames();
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
        if path == "/action/pick":
            BENCH.start_pick_and_place()
        elif path == "/action/pause":
            BENCH.set_paused(True)
        elif path == "/action/resume":
            BENCH.set_paused(False)
        elif BENCH.playing:
            self._send(409, json.dumps(BENCH.state()).encode(), "application/json")
            return
        elif path == "/action/reset":
            BENCH.lead_in = False
            BENCH.noise = 0.0
            BENCH.reload()
        elif path == "/action/noise-up":
            BENCH.set_noise(BENCH.noise + 0.001)
        elif path == "/action/noise-down":
            BENCH.set_noise(BENCH.noise - 0.001)
        elif path == "/action/randomize":
            BENCH.randomize_scene()
        elif path == "/action/fixture":
            was_randomized = BENCH.randomized
            BENCH.lead_in = not BENCH.lead_in
            BENCH.reload()
            if was_randomized:
                BENCH.randomize_scene()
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
    png += chunk(b"IDAT", zlib.compress(raw, 1))
    png += chunk(b"IEND", b"")
    return png


def inspector_port() -> int:
    raw = os.environ.get("INSPECT_PORT", str(PORT))
    try:
        port = int(raw)
    except ValueError as exc:
        raise SystemExit(f"INSPECT_PORT must be an integer, got {raw!r}") from exc
    if not 1 <= port <= 65535:
        raise SystemExit(f"INSPECT_PORT must be between 1 and 65535, got {port}")
    return port


def main() -> None:
    global BENCH
    port = inspector_port()
    try:
        server = ThreadingHTTPServer((HOST, port), Handler)
    except OSError as exc:
        if exc.errno in {48, 98}:
            print(
                f"port {port} is already in use. "
                f"Open http://{HOST}:{port} if the inspector is already running, "
                "or start this checkout on another port, for example INSPECT_PORT=8766.",
                file=sys.stderr,
            )
            raise SystemExit(1) from exc
        raise
    BENCH = Bench()
    print(f"inspector: http://{HOST}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
