from app.models import CostBreakdown
from app.utils.logger import debug


# Estimate fuel, lodging, meals, and total budget
def estimate_costs(
    total_distance_km: float,
    nights: int,
    days: int,
    travelers: int,
    country_mix: list[str],
    season_month: int,
    fuel_baselines: dict,
    cost_baselines: dict,
) -> CostBreakdown:
    """
    Use baseline dictionaries to produce a rough cost estimate.
    """
    avg_consumption_l_per_100km = 7.0
    default_fuel_price = 1.8
    fuel_prices = []
    for country in country_mix:
        data = fuel_baselines.get(country.upper()) if fuel_baselines else None
        if data:
            if "petrol_eur_per_liter" in data:
                fuel_prices.append(data["petrol_eur_per_liter"])
            elif "diesel_eur_per_liter" in data:
                fuel_prices.append(data["diesel_eur_per_liter"])
    eur_per_liter = fuel_prices[0] if fuel_prices else default_fuel_price
    fuel_liters = (total_distance_km / 100.0) * avg_consumption_l_per_100km
    fuel_eur = fuel_liters * eur_per_liter

    default_hotel = 100.0
    lodging_rates = []
    for country in country_mix:
        data = cost_baselines.get(country.upper()) if cost_baselines else None
        if data:
            hotel_data = data.get("hotel_midrange_per_night_eur")
            if hotel_data:
                if "mid" in hotel_data:
                    lodging_rates.append(hotel_data["mid"])
                elif "high" in hotel_data and "low" in hotel_data:
                    lodging_rates.append((hotel_data["high"] + hotel_data["low"]) / 2)
                elif "high" in hotel_data:
                    lodging_rates.append(hotel_data["high"])
                elif "low" in hotel_data:
                    lodging_rates.append(hotel_data["low"])
    lodging_rate = lodging_rates[0] if lodging_rates else default_hotel
    lodging_eur = lodging_rate * max(nights, 0)

    default_meal = 15.0
    meal_rates = []
    for country in country_mix:
        data = cost_baselines.get(country.upper()) if cost_baselines else None
        if data:
            meal_data = data.get("meal_per_person_eur")
            if meal_data:
                if "mid" in meal_data:
                    meal_rates.append(meal_data["mid"])
                elif "low" in meal_data:
                    meal_rates.append(meal_data["low"])
                elif "high" in meal_data:
                    meal_rates.append(meal_data["high"])
    meal_rate = meal_rates[0] if meal_rates else default_meal
    meals_eur = meal_rate * travelers * days * 2

    activities_eur = 15.0 * travelers * days

    total_eur = fuel_eur + lodging_eur + meals_eur + activities_eur
    total_eur_min = total_eur * 0.85
    total_eur_max = total_eur * 1.15

    result = CostBreakdown(
        total_distance_km=total_distance_km,
        fuel_eur=fuel_eur,
        lodging_eur=lodging_eur,
        meals_eur=meals_eur,
        activities_eur=activities_eur,
        total_eur_min=total_eur_min,
        total_eur_max=total_eur_max,
    )
    debug("costing:", result)
    return result
