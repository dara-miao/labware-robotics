"""Load the bench scene and the lead-in holder variant."""

from __future__ import annotations

from pathlib import Path

import mujoco

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "models" / "scene.xml"


def load_model(lead_in: bool = False) -> mujoco.MjModel:
    if not lead_in:
        return mujoco.MjModel.from_xml_path(str(SCENE))
    from vial_bench.fixture import compile_lead_in

    return compile_lead_in(SCENE)
