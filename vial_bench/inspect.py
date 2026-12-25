"""Live inspection state for the viewer toggles."""

from __future__ import annotations

import mujoco

from vial_bench.checks import ContactAudit
from vial_bench.observe import compare_observations
from vial_bench.pick import score_seat, stage_of
from vial_bench.sim2real import compare_sim_to_real


class Inspector:
    def __init__(self):
        self.show_contact = True
        self.show_success = True
        self.show_label = True
        self.show_sim2real = True
        self.last_guard = None
        self.deepest = 0.0
        self.deepest_pair = ("", "")
        self.peak_force_n = 0.0
        self.energy_gain = 0.0
        self.flags = []
        self.audit = None

    def toggle(self, name: str) -> None:
        attr = {
            "contact": "show_contact",
            "success": "show_success",
            "label": "show_label",
            "sim2real": "show_sim2real",
        }[name]
        setattr(self, attr, not getattr(self, attr))

    def reset_audit(self, model: mujoco.MjModel) -> None:
        self.audit = ContactAudit(model)
        self.last_guard = None
        self.deepest = 0.0
        self.deepest_pair = ("", "")
        self.peak_force_n = 0.0
        self.energy_gain = 0.0
        self.flags = []

    def note_contacts(self, model: mujoco.MjModel, data: mujoco.MjData) -> None:
        if self.audit is None:
            self.audit = ContactAudit(model)
        self.audit(model, data)
        vial = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "vial")
        reading = self.audit.snapshot(float(data.xpos[vial][2]))
        self.deepest = reading["deepest_penetration_m"]
        self.deepest_pair = tuple(reading["deepest_pair"])
        self.peak_force_n = reading["peak_force_n"]
        self.energy_gain = reading["energy_gain"]
        self.flags = list(reading["flags"])

    def finish(self, guard: dict) -> None:
        self.last_guard = guard
        self.deepest = guard["deepest_penetration_m"]
        self.deepest_pair = tuple(guard["deepest_pair"])
        self.peak_force_n = float(guard.get("peak_force_n", 0.0))
        self.energy_gain = float(guard.get("energy_gain", 0.0))
        self.flags = list(guard["flags"])

    def overlay(self, model: mujoco.MjModel, data: mujoco.MjData) -> list[tuple]:
        scored = score_seat(model, data)
        scored.label = "seated" if scored.seated else scored.reason
        scored.stage = "done" if scored.seated else stage_of(
            type("R", (), {
                "seated": scored.seated,
                "grasped": True,
                "lifted": True,
                "held_at_place": True,
                "reason": scored.reason,
                "upright": scored.upright,
                "vial_pos": scored.vial_pos,
                "holder_xy": scored.holder_xy,
            })()
        )
        if self.last_guard is not None:
            label = self.last_guard["label"]
            stage = self.last_guard["stage"]
            success = self.last_guard["success"]
            trustworthy = self.last_guard["trustworthy"]
            flags = self.last_guard["flags"]
            deepest = self.last_guard["deepest_penetration_m"]
            pair = self.last_guard["deepest_pair"]
            peak_force = self.last_guard.get("peak_force_n", self.peak_force_n)
        else:
            label = "running" if not scored.seated else "seated"
            stage = scored.stage
            success = scored.success
            trustworthy = self.flags == []
            flags = self.flags
            deepest = self.deepest
            pair = self.deepest_pair
            peak_force = self.peak_force_n

        texts = []
        font = mujoco.mjtFontScale.mjFONTSCALE_150
        if self.show_contact:
            texts.append((
                font,
                mujoco.mjtGridPos.mjGRID_TOPLEFT,
                "Contact",
                f"{'Trustworthy' if trustworthy else 'Check contact'}\n"
                f"Deepest {abs(deepest) * 1000:.2f} mm\n"
                f"{pair[0] or 'none'} / {pair[1] or 'none'}\n"
                f"Peak force {peak_force:.2f} N\n"
                f"{'No flags' if not flags else ', '.join(flags)}",
            ))
        if self.show_success:
            texts.append((
                font,
                mujoco.mjtGridPos.mjGRID_TOPRIGHT,
                "Success check",
                f"In hole: {'yes' if success['in_hole'] else 'no'}\n"
                f"Upright: {'yes' if success['upright'] else 'no'}\n"
                f"Released: {'yes' if success['released'] else 'no'}\n"
                f"Seated: {'yes' if success['seated'] else 'no'}",
            ))
        if self.show_label:
            texts.append((
                font,
                mujoco.mjtGridPos.mjGRID_BOTTOMLEFT,
                "Failure label",
                f"Label: {label}\nStage: {stage}",
            ))
        if self.show_sim2real:
            comparison = compare_sim_to_real(
                [{"label": label}] if self.last_guard is not None else []
            )
            observed = compare_observations(model, data)
            texts.append((
                font,
                mujoco.mjtGridPos.mjGRID_BOTTOMRIGHT,
                "Sim to real",
                f"{comparison['status']}\n"
                f"same seat check: {comparison['same_success_check']}\n"
                f"sensor agrees: {observed['success_agrees']}\n"
                "1 contact  2 success  3 label  4 sim-real\n"
                "P pick  F fixture  D randomize  N noise",
            ))
        return texts

    def panel(self, model: mujoco.MjModel, data: mujoco.MjData) -> dict:
        """JSON state for the browser inspector."""
        scored = score_seat(model, data)
        guard = self.last_guard
        return {
            "contact": {
                "visible": self.show_contact,
                "trustworthy": (self.flags == []) if guard is None else guard["trustworthy"],
                "deepest_penetration_m": self.deepest if guard is None else guard["deepest_penetration_m"],
                "deepest_pair": list(self.deepest_pair if guard is None else guard["deepest_pair"]),
                "peak_force_n": self.peak_force_n if guard is None else guard.get("peak_force_n", self.peak_force_n),
                "energy_gain": self.energy_gain if guard is None else guard.get("energy_gain", self.energy_gain),
                "flags": self.flags if guard is None else guard["flags"],
            },
            "success": {
                "visible": self.show_success,
                **(scored.success if guard is None else guard["success"]),
            },
            "label": {
                "visible": self.show_label,
                "ran": guard is not None,
                "label": None if guard is None else guard["label"],
                "stage": None if guard is None else guard["stage"],
                "reason": None if guard is None else guard["reason"],
            },
            "sim2real": {
                "visible": self.show_sim2real,
                **compare_sim_to_real([] if guard is None else [{"label": guard["label"]}]),
                "observations": compare_observations(model, data),
            },
        }
