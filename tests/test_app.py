import os
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("GROQ_API_KEY", "test-key")
import app as app_module  # noqa: E402

FORM = dict(tv=2, washing_machine=0.5, mobile_charging=2, kitchen_chimney=0.5, lpg_gas=0.4,
            fan=8, ac=3, water_heater=0.5, wifi_router=24, water_pump=0.5, lights=5,
            lights_time=5, transportation="car", waste=1, diet="non-vegetarian")


@pytest.fixture
def client(monkeypatch):
    fake_llm = MagicMock()
    fake_llm.invoke.return_value.content = "**Medium** footprint.\nUse the fan more."
    monkeypatch.setattr(app_module, "llm", fake_llm)
    return TestClient(app_module.app), fake_llm


def test_homepage_renders(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200
    assert "carbonAI" in r.text


def test_calculate_shows_total_category_and_recommendations(client):
    c, fake_llm = client
    r = c.post("/calculate", data=FORM)
    assert r.status_code == 200
    assert "18.92 kg CO" in r.text
    assert "<strong>medium</strong>" in r.text
    assert "<b>Medium</b> footprint.<br>Use the fan more." in r.text
    prompt = fake_llm.invoke.call_args.args[0]
    assert "Total: 18.92 kg CO₂" in prompt


def test_missing_field_is_rejected(client):
    c, fake_llm = client
    data = dict(FORM)
    del data["ac"]
    assert c.post("/calculate", data=data).status_code == 422
    fake_llm.invoke.assert_not_called()


UNAVAILABLE = "AI recommendations are unavailable right now"


def test_llm_error_still_shows_footprint(client):
    c, fake_llm = client
    fake_llm.invoke.side_effect = RuntimeError("Error code: 401 - Invalid API Key")
    r = c.post("/calculate", data=FORM)
    assert r.status_code == 200
    assert "18.92 kg CO" in r.text
    assert UNAVAILABLE in r.text


def test_missing_api_key_disables_llm(monkeypatch):
    monkeypatch.setattr(app_module, "groq_api_key", None)
    assert app_module.build_llm() is None
    monkeypatch.setattr(app_module, "llm", None)
    r = TestClient(app_module.app).post("/calculate", data=FORM)
    assert r.status_code == 200
    assert UNAVAILABLE in r.text


def test_llm_output_is_html_escaped(client):
    c, fake_llm = client
    fake_llm.invoke.return_value.content = "<script>alert(1)</script> **Tip**"
    r = c.post("/calculate", data=FORM)
    assert "<script>alert(1)</script>" not in r.text
    assert "&lt;script&gt;" in r.text
    assert "<b>Tip</b>" in r.text


def test_default_model_is_current(monkeypatch):
    monkeypatch.setattr(app_module, "groq_api_key", "test-key")
    assert app_module.build_llm().model_name == "openai/gpt-oss-120b"
