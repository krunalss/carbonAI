import json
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
    fake_llm.invoke.return_value.content = json.dumps({"tips": [
        {"emoji": "❄️", "title": "Raise the AC to 26 °C", "text": "Use the fan first.", "saving_kg": 1.5},
        {"emoji": "🥗", "title": "Try veg days", "text": "Two a week helps.", "saving_kg": None},
    ]})
    monkeypatch.setattr(app_module, "llm", fake_llm)
    return TestClient(app_module.app), fake_llm


def test_homepage_renders(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200
    assert "carbonAI" in r.text


def test_calculate_shows_total_category_and_tip_cards(client):
    c, fake_llm = client
    r = c.post("/calculate", data=FORM)
    assert r.status_code == 200
    assert "18.92" in r.text
    assert "on the right track" in r.text
    assert "Electricity is 53% of your day" in r.text
    assert "111 km" in r.text  # 18.92 kg / 0.17 kg per km
    assert "cut your day by 8%" in r.text  # tips save 1.5 of 18.92 kg
    assert "6.9 tonnes" in r.text
    assert "Raise the AC to 26 °C" in r.text
    assert "Saves ~1.5 kg CO₂ a day" in r.text
    assert "AI tip for you · 2 of 2" in r.text
    prompt = fake_llm.invoke.call_args.args[0]
    assert "total 18.92" in prompt


def test_breakdown_is_sorted_biggest_first(client):
    c, _ = client
    r = c.post("/calculate", data=FORM)
    assert r.text.index("Electricity") < r.text.index("Diet") < r.text.index("Transport")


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
    assert "18.92" in r.text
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
    fake_llm.invoke.return_value.content = json.dumps(
        {"tips": [{"emoji": "💡", "title": "<script>alert(1)</script>", "text": "Tip"}]})
    r = c.post("/calculate", data=FORM)
    assert "<script>alert(1)</script>" not in r.text
    assert "&lt;script&gt;" in r.text


def test_unparseable_llm_output_shows_notice(client):
    c, fake_llm = client
    fake_llm.invoke.return_value.content = "Sorry, here are some tips in prose."
    r = c.post("/calculate", data=FORM)
    assert r.status_code == 200
    assert UNAVAILABLE in r.text


def test_parse_tips_handles_code_fences_and_limits():
    raw = "```json\n" + json.dumps({"tips": [
        {"emoji": "💡", "title": f"Tip {i}", "text": "Do it", "saving_kg": -1} for i in range(10)
    ] + [{"title": "", "text": "skipped"}]}) + "\n```"
    tips = app_module.parse_tips(raw)
    assert len(tips) == app_module.MAX_TIPS
    assert tips[0] == {"emoji": "💡", "title": "Tip 0", "text": "Do it", "saving_kg": None}


def test_default_model_is_current(monkeypatch):
    monkeypatch.setattr(app_module, "groq_api_key", "test-key")
    assert app_module.build_llm().model_name == "openai/gpt-oss-120b"
