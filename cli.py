# CLI entrypoint (Typer/argparse) to orchestrate planning
import sys

import typer
from app.exceptions import GeocodingError, ItineraryBuildError, POIError, RoutingError
from app.itinerary_runner import build_itinerary  # a small orchestrator
from app.models import TripRequest
from app.render.markdown import render_markdown
from app.serializers import itinerary_to_json
from app.utils.logger import enable_debug

app = typer.Typer()

@app.command()
def plan(
    origin: str,
    destination: str,
    days: int,
    month: int = typer.Option(6, help="1–12"),
    travelers: int = typer.Option(2),
    round_trip: bool = typer.Option(False, "--round-trip/--one-way"),
    exploration_level: float = typer.Option(
        0.4,
        min=0.0,
        max=1.0,
        help="0.0 very direct, 1.0 very exploratory",
    ),
    json_output: bool = typer.Option(False, "--json", help="Output JSON instead of Markdown"),
    debug: bool = typer.Option(False, "--debug", help="Enable verbose debug logging"),
):
    if debug:
        enable_debug()
    trip_request = TripRequest(
        origin=origin,
        destination=destination,
        start_date=None,
        total_days=days,
        travelers=travelers,
        trip_type="round_trip" if round_trip else "one_way",
        exploration_level=exploration_level,
        month=month,
    )

    try:
        stops, day_plans, costs = build_itinerary(trip_request)
    except (RoutingError, GeocodingError, POIError, ItineraryBuildError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        if debug:
            raise
        raise typer.Exit(code=1) from None

    if json_output:
        typer.echo(itinerary_to_json(trip_request, stops, day_plans, costs))
    else:
        md = render_markdown(trip_request, stops, day_plans, costs)
        typer.echo(md)

if __name__ == "__main__":
    app()
