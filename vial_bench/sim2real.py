"""Compare simulated labels with real SO-101 attempts that use the same seat check."""

from __future__ import annotations

from pathlib import Path

from vial_bench.logbook import read_log

REAL_LOG = Path(__file__).resolve().parents[1] / "data" / "real_trials.jsonl"

REQUIRED_REAL_FIELDS = (
    "label",
    "stage",
    "success",
    "vial_pos",
    "upright",
    "released",
)


def load_real_trials(path: Path | None = None) -> list[dict]:
    path = REAL_LOG if path is None else path
    if not path.exists():
        return []
    return read_log(path)


def compare_sim_to_real(sim_rows: list[dict], real_rows: list[dict] | None = None) -> dict:
    real_rows = load_real_trials() if real_rows is None else real_rows
    sim_labels = [row.get("label") for row in sim_rows]
    if not real_rows:
        return {
            "status": "waiting_for_real_runs",
            "same_success_check": True,
            "sim_attempts": len(sim_rows),
            "real_attempts": 0,
            "sim_labels": sim_labels,
            "needed_real_fields": list(REQUIRED_REAL_FIELDS),
            "note": "Record the real vial pose, upright score, and release, then score the seat with the same three checks.",
        }
    missing = [
        index
        for index, row in enumerate(real_rows)
        if any(field not in row for field in REQUIRED_REAL_FIELDS)
    ]
    real_labels = [row.get("label") for row in real_rows]
    paired = min(len(sim_labels), len(real_labels))
    matches = sum(1 for index in range(paired) if sim_labels[index] == real_labels[index])
    return {
        "status": "compared",
        "same_success_check": True,
        "sim_attempts": len(sim_rows),
        "real_attempts": len(real_rows),
        "paired": paired,
        "label_matches": matches,
        "missing_fields": missing,
        "sim_labels": sim_labels,
        "real_labels": real_labels,
    }
