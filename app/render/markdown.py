from app.models import CostBreakdown, DayPlan, Stop, TripRequest


# Convert itinerary data models into Markdown text
def render_markdown(
    trip_request: TripRequest,
    stops: list[Stop],
    day_plans: list[DayPlan],
    costs: CostBreakdown,
) -> str:
    lines = []
    lines.append(f"# Roadtrip from {trip_request.origin} to {trip_request.destination}")
    lines.append("")
    lines.append(f"- Total days: {trip_request.total_days}")
    lines.append(f"- Exploration level: {trip_request.exploration_level}")
    lines.append("")
    lines.append("## Day Plans")
    for day in day_plans:
        lines.append(f"### Day {day.day_index}: {day.from_stop.name} → {day.to_stop.name}")
        lines.append(f"- Distance: {day.distance_km:.1f} km, Drive: {day.drive_time_hours:.1f} h")
        lines.append(f"- Route: {day.route_description}")
        lines.append(f"- Notes: {'; '.join(day.notes)}")
        if day.food_suggestions:
            lines.append(f"- Food: {', '.join(day.food_suggestions)}")
        lines.append("")

    if costs:
        lines.append("## Costs (EUR)")
        lines.append(f"- Fuel: EUR {costs.fuel_eur:,.0f}")
        lines.append(f"- Lodging: EUR {costs.lodging_eur:,.0f}")
        lines.append(f"- Meals: EUR {costs.meals_eur:,.0f}")
        lines.append(f"- Activities: EUR {costs.activities_eur:,.0f}")
        lines.append(f"- Estimated total: EUR {costs.total_eur_min:,.0f} – EUR {costs.total_eur_max:,.0f}")
    return "\n".join(lines)
