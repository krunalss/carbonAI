import pytest

from calculator import (
    DIET_FACTORS,
    ELECTRICITY_FACTOR,
    calculate_footprint,
    classify,
    insights,
    potential,
    electricity_kwh,
)


def footprint(**overrides):
    args = dict(usage_hours={}, lights=0, lights_time=0, lpg_kg=0, waste_kg=0,
                transportation="walk", diet="vegan")
    args.update(overrides)
    return calculate_footprint(**args)


def test_electricity_kwh_sums_appliances_and_lights():
    # 2 h TV (0.15 kW) + 1 h AC (2.5 kW) + 5 lights for 4 h (0.05 kW each)
    assert electricity_kwh({"tv": 2, "ac": 1}, lights=5, lights_time=4) == pytest.approx(0.3 + 2.5 + 1.0)


def test_unknown_appliance_raises():
    with pytest.raises(KeyError):
        electricity_kwh({"toaster": 1})


def test_minimal_day_is_just_a_vegan_diet():
    result = footprint()
    assert result["total"] == pytest.approx(DIET_FACTORS["vegan"])
    assert result["electricity"] == result["lpg"] == result["waste"] == result["transport"] == 0


def test_breakdown_adds_up_to_total():
    result = footprint(usage_hours={"ac": 3, "fan": 8}, lights=5, lights_time=5,
                       lpg_kg=0.4, waste_kg=1, transportation="car", diet="non-vegetarian")
    parts = sum(v for k, v in result.items() if k != "total")
    assert result["total"] == pytest.approx(parts)
    assert result["electricity"] == pytest.approx((7.5 + 0.6 + 1.25) * ELECTRICITY_FACTOR)
    assert result["lpg"] == pytest.approx(0.4 * 2.983)
    assert result["transport"] == 2.5


def test_form_diet_options_are_all_known():
    # Each option in templates/calculator.html must have its own factor
    for diet in ("vegetarian", "non-vegetarian", "vegan"):
        assert diet in DIET_FACTORS


def test_unknown_diet_falls_back_to_vegetarian_and_case_is_ignored():
    assert footprint(diet="keto")["diet"] == DIET_FACTORS["vegetarian"]
    assert footprint(diet="VEGAN")["diet"] == DIET_FACTORS["vegan"]


@pytest.mark.parametrize("total, expected", [
    (0, "low"), (9.99, "low"), (10, "medium"), (29.99, "medium"), (30, "high"), (75, "high"),
])
def test_classify(total, expected):
    assert classify(total) == expected


def test_insights_scale_with_the_footprint():
    day = insights(10.0)
    assert day["yearly_tonnes"] == pytest.approx(3.65)
    assert day["car_km"] == 59
    assert day["trees"] == 174
    assert insights(20.0)["india_ratio"] == pytest.approx(2 * day["india_ratio"])


def test_potential_never_goes_below_zero():
    assert potential(10, [2, 3]) == {"saved": 5, "after": 5, "percent": 50}
    assert potential(4, [3, 3])["after"] == 0
