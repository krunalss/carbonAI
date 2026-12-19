from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import json
import logging

from calculator import calculate_footprint, classify, insights, potential, LOW_MAX, MEDIUM_MAX

# Load environment variables
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
# Groq retires models over time; override with the GROQ_MODEL env var without a code change
groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Initialize FastAPI
app = FastAPI()

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Load Jinja2 templates
templates = Jinja2Templates(directory="templates")

logger = logging.getLogger("carbonai")


def build_llm():
    """Create the Groq client, or return None when no API key is configured."""
    if not groq_api_key:
        logger.warning("GROQ_API_KEY is not set; AI recommendations are disabled.")
        return None
    return ChatGroq(groq_api_key=groq_api_key, model=groq_model)


llm = build_llm()


MAX_TIPS = 6


def parse_tips(text):
    """Turn the LLM's JSON answer into a list of tip cards.

    Each card is a dict with "emoji", "title", "text" and "saving_kg" (a
    number or None). Anything that isn't valid JSON in the expected shape
    raises ValueError.
    """
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ValueError("no JSON object in LLM response")
    data = json.loads(text[start:end + 1])
    tips = []
    for item in data.get("tips", [])[:MAX_TIPS]:
        title = str(item.get("title", "")).strip()
        body = str(item.get("text", "")).strip()
        if not title or not body:
            continue
        saving = item.get("saving_kg")
        tips.append({
            "emoji": str(item.get("emoji", "💡")).strip()[:4] or "💡",
            "title": title[:80],
            "text": body[:400],
            "saving_kg": round(float(saving), 2) if isinstance(saving, (int, float)) and saving > 0 else None,
        })
    if not tips:
        raise ValueError("LLM response had no usable tips")
    return tips


def get_recommendations(prompt_text):
    """Ask the LLM for tip cards, or return None if anything goes wrong.

    A missing or invalid API key, a retired model, a rate limit, a network
    error or an unparseable answer should not stop the user from seeing their
    footprint, so every failure is logged and the page shows a notice instead.
    """
    if llm is None:
        return None
    try:
        response = llm.invoke(prompt_text)
        return parse_tips(response.content)
    except Exception:
        logger.exception("Getting recommendations from Groq failed")
        return None


@app.get("/")
async def homepage(request: Request):
    return templates.TemplateResponse(request, "calculator.html")

@app.post("/calculate")
async def calculate(
    request: Request,
    tv: float = Form(...),
    washing_machine: float = Form(...),
    mobile_charging: float = Form(...),
    kitchen_chimney: float = Form(...),
    lpg_gas: float = Form(...),
    fan: float = Form(...),
    ac: float = Form(...),
    water_heater: float = Form(...),
    wifi_router: float = Form(...),
    water_pump: float = Form(...),
    lights: int = Form(...),
    lights_time: float = Form(...),
    transportation: str = Form(...),
    waste: float = Form(...),
    diet: str = Form(...)
):
    usage_hours = {
        "tv": tv,
        "washing_machine": washing_machine,
        "mobile_charging": mobile_charging,
        "kitchen_chimney": kitchen_chimney,
        "fan": fan,
        "ac": ac,
        "water_heater": water_heater,
        "wifi_router": wifi_router,
        "water_pump": water_pump,
    }
    footprint = calculate_footprint(
        usage_hours, lights, lights_time, lpg_gas, waste, transportation, diet
    )
    total_footprint = footprint["total"]
    category = classify(total_footprint)

    prompt_text = f"""
You are a friendly sustainability coach. A user in India logged one day of activity:
- TV {tv} h, washing machine {washing_machine} h, mobile charging {mobile_charging} h
- kitchen chimney {kitchen_chimney} h, LPG {lpg_gas} kg, fan {fan} h, AC {ac} h
- water heater {water_heater} h, wifi router {wifi_router} h, water pump {water_pump} h
- {lights} lights for {lights_time} h, waste {waste} kg, transport: {transportation}, diet: {diet}

Daily footprint (kg CO2): electricity {footprint["electricity"]:.2f}, LPG {footprint["lpg"]:.2f},
waste {footprint["waste"]:.2f}, transport {footprint["transport"]:.2f}, diet {footprint["diet"]:.2f},
total {total_footprint:.2f}, which is "{category}" (low < {LOW_MAX:g}, medium < {MEDIUM_MAX:g}, high above).

Give 4 to {MAX_TIPS} practical tips, biggest impact first, aimed at this user's largest sources.
Each tip is shown on its own phone-sized card, so keep the title under 8 words and the text
under 35 words, plain text with no markdown. Estimate the daily saving in kg CO2 if you can.

Reply with only this JSON:
{{"tips": [{{"emoji": "❄️", "title": "...", "text": "...", "saving_kg": 1.2}}]}}
"""

    tips = get_recommendations(prompt_text)

    sources = [
        ("⚡", "Electricity", footprint["electricity"]),
        ("🔥", "LPG cooking", footprint["lpg"]),
        ("🚗", "Transport", footprint["transport"]),
        ("🍽️", "Diet", footprint["diet"]),
        ("🗑️", "Waste", footprint["waste"]),
    ]
    sources.sort(key=lambda s: s[2], reverse=True)
    breakdown = [
        {"emoji": e, "label": label, "kg": kg,
         "percent": round(100 * kg / total_footprint) if total_footprint else 0}
        for e, label, kg in sources
    ]

    savings = [t["saving_kg"] for t in tips or [] if t["saving_kg"]]
    personal = insights(total_footprint)
    top = breakdown[0]

    return templates.TemplateResponse(request, "result.html", {
        "total": total_footprint,
        "yearly_tonnes": personal["yearly_tonnes"],
        "category": category,
        "low_max": LOW_MAX,
        "medium_max": MEDIUM_MAX,
        "breakdown": breakdown,
        "top": top,
        "insights": personal,
        "potential": potential(total_footprint, savings) if savings else None,
        "tips": tips,
    })
