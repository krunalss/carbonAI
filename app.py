from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import html
import logging
import re

from calculator import calculate_footprint, classify, LOW_MAX, MEDIUM_MAX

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


def get_recommendations(prompt_text):
    """Ask the LLM for recommendations as safe HTML, or return None if it fails.

    A missing or invalid API key, a rate limit or a network error should not
    stop the user from seeing their footprint, so every failure is logged and
    the page shows a friendly notice instead.
    """
    if llm is None:
        return None
    try:
        response = llm.invoke(prompt_text)
    except Exception:
        logger.exception("Groq request failed")
        return None
    text = html.escape(response.content)
    return re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text.replace("\n", "<br>"))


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
    electricity_emissions = footprint["electricity"]
    lpg_emissions = footprint["lpg"]
    waste_emissions = footprint["waste"]
    transport_emissions = footprint["transport"]
    diet_emissions = footprint["diet"]
    total_footprint = footprint["total"]

    # Prepare prompt for LLM
    prompt_text = f"""
    User's daily activity data:
    - TV: {tv} hrs, Washing Machine: {washing_machine} hrs, Mobile Charging: {mobile_charging} hrs
    - Kitchen Chimney: {kitchen_chimney} hrs, LPG: {lpg_gas} kg, Fan: {fan} hrs, AC: {ac} hrs
    - Water Heater: {water_heater} hrs, Wifi Router: {wifi_router} hrs, Water Pump: {water_pump} hrs
    - Lights: {lights} x {lights_time} hrs, Waste: {waste} kg, Transportation: {transportation}
    - Diet: {diet}

    **Carbon Footprint Breakdown:**
    - Electricity: {electricity_emissions:.2f} kg CO₂
    - LPG: {lpg_emissions:.2f} kg CO₂
    - Waste: {waste_emissions:.2f} kg CO₂
    - Transport: {transport_emissions:.2f} kg CO₂
    - Diet: {diet_emissions:.2f} kg CO₂
    - **Total: {total_footprint:.2f} kg CO₂**

    Classify this footprint as "low" (0 - {LOW_MAX:g} kg), "medium" ({LOW_MAX:g} - {MEDIUM_MAX:g} kg), or "high" ({MEDIUM_MAX:g}+ kg).
    Provide clear and structured recommendations to reduce emissions in a sustainable way.
    """

    formatted_recommendations = get_recommendations(prompt_text)

    # Define emission ranges
    emission_ranges = {
        "low": f"0 - {LOW_MAX:g} kg CO₂",
        "medium": f"{LOW_MAX:g} - {MEDIUM_MAX:g} kg CO₂",
        "high": f"{MEDIUM_MAX:g}+ kg CO₂"
    }

    return templates.TemplateResponse(request, "result.html", {
        "carbon_emission": f"{total_footprint:.2f}",
        "category": classify(total_footprint),
        "emission_ranges": emission_ranges,
        "recommendations": formatted_recommendations
    })
