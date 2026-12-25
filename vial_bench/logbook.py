"""Write every attempt as one JSON line that a later real run can reuse."""

from __future__ import annotations

import json
from pathlib import Path


def write_log(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(_plain(row)) + "\n")
    return path


def read_log(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def attempt_row(experiment: str, guard: dict, extra: dict | None = None) -> dict:
    row = {
        "experiment": experiment,
        "label": guard.get("label"),
        "stage": guard.get("stage"),
        "seated": guard.get("seated"),
        "reason": guard.get("reason"),
        "success": guard.get("success"),
        "trustworthy": guard.get("trustworthy"),
        "flags": guard.get("flags"),
        "deepest_penetration_m": guard.get("deepest_penetration_m"),
        "deepest_pair": guard.get("deepest_pair"),
        "peak_force_n": guard.get("peak_force_n"),
        "energy_gain": guard.get("energy_gain"),
        "source": "simulation",
    }
    if extra:
        row.update(extra)
    return row


def _plain(value):
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "tolist"):
        return value.tolist()
    if hasattr(value, "item"):
        return value.item()
    return value
