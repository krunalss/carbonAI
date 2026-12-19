"""Carbon footprint calculation for carbonAI.

All values are daily estimates in kg CO2. The emission factors use Indian
averages (for example the grid factor of 0.82 kg CO2 per kWh).
"""

# Average appliance power ratings in kW
POWER_RATINGS = {
    "tv": 0.15,
    "washing_machine": 1.0,
    "mobile_charging": 0.01,
    "kitchen_chimney": 0.25,
    "fan": 0.075,
    "ac": 2.5,
    "water_heater": 2.0,
    "wifi_router": 0.01,
    "water_pump": 1.5,
    "lights": 0.05,  # per LED light
}

ELECTRICITY_FACTOR = 0.82  # kg CO2 per kWh (India grid average)
LPG_FACTOR = 2.983  # kg CO2 per kg of LPG
WASTE_FACTOR = 0.15  # kg CO2 per kg of waste

# kg CO2 per trip (rough estimate for one daily trip)
TRANSPORT_FACTORS = {
    "car": 2.5,
    "bike": 1.0,
    "public": 1.5,
    "walk": 0.0,
}

# kg CO2 per day
DIET_FACTORS = {
    "vegan": 2.0,
    "vegetarian": 3.5,
    "omnivore": 5.0,
    "non-vegetarian": 5.0,
    "meat-heavy": 7.0,
}
DEFAULT_DIET = "vegetarian"

# Daily footprint bands, in kg CO2
LOW_MAX = 10.0
MEDIUM_MAX = 30.0


def electricity_kwh(usage_hours, lights=0, lights_time=0.0):
    """Daily electricity use in kWh.

    usage_hours maps appliance names from POWER_RATINGS (except "lights")
    to hours of use. Unknown appliance names raise KeyError.
    """
    kwh = sum(hours * POWER_RATINGS[name] for name, hours in usage_hours.items())
    return kwh + lights * lights_time * POWER_RATINGS["lights"]


def calculate_footprint(usage_hours, lights, lights_time, lpg_kg, waste_kg,
                        transportation, diet):
    """Return the emissions breakdown and the total, in kg CO2 per day."""
    breakdown = {
        "electricity": electricity_kwh(usage_hours, lights, lights_time) * ELECTRICITY_FACTOR,
        "lpg": lpg_kg * LPG_FACTOR,
        "waste": waste_kg * WASTE_FACTOR,
        "transport": TRANSPORT_FACTORS.get(transportation.lower(), 0.0),
        "diet": DIET_FACTORS.get(diet.lower(), DIET_FACTORS[DEFAULT_DIET]),
    }
    breakdown["total"] = sum(breakdown.values())
    return breakdown


def classify(total_kg):
    """Classify a daily footprint as "low", "medium" or "high"."""
    if total_kg < LOW_MAX:
        return "low"
    if total_kg < MEDIUM_MAX:
        return "medium"
    return "high"


# Rough reference values for putting a footprint in everyday terms
INDIA_AVG_KG_PER_DAY = 2000 / 365  # ~2.0 t CO2 per person per year
WORLD_AVG_KG_PER_DAY = 4700 / 365  # ~4.7 t CO2 per person per year
TREE_KG_PER_YEAR = 21.0  # CO2 one mature tree absorbs in a year
CAR_KG_PER_KM = 0.17  # average petrol car
PHONE_CHARGE_KG = 0.008  # one full smartphone charge


def insights(total_kg):
    """Everyday comparisons for a daily footprint."""
    yearly = total_kg * 365
    return {
        "yearly_tonnes": yearly / 1000,
        "india_ratio": total_kg / INDIA_AVG_KG_PER_DAY,
        "world_ratio": total_kg / WORLD_AVG_KG_PER_DAY,
        "india_avg": INDIA_AVG_KG_PER_DAY,
        "world_avg": WORLD_AVG_KG_PER_DAY,
        "trees": round(yearly / TREE_KG_PER_YEAR),
        "car_km": round(total_kg / CAR_KG_PER_KM),
        "phone_charges": round(total_kg / PHONE_CHARGE_KG),
    }


def potential(total_kg, savings_kg):
    """Footprint after the suggested savings, never below zero."""
    saved = min(sum(savings_kg), total_kg)
    after = total_kg - saved
    return {
        "saved": saved,
        "after": after,
        "percent": round(100 * saved / total_kg) if total_kg else 0,
    }
