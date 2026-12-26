import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inspect_app.py"


def load_inspect_app():
    spec = importlib.util.spec_from_file_location("inspect_app", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_inspector_port_defaults_to_8765(monkeypatch):
    monkeypatch.delenv("INSPECT_PORT", raising=False)
    assert load_inspect_app().inspector_port() == 8765


def test_inspector_port_reads_the_environment(monkeypatch):
    monkeypatch.setenv("INSPECT_PORT", "8766")
    assert load_inspect_app().inspector_port() == 8766


def test_inspector_port_rejects_a_bad_value(monkeypatch):
    monkeypatch.setenv("INSPECT_PORT", "nope")
    with pytest.raises(SystemExit):
        load_inspect_app().inspector_port()
