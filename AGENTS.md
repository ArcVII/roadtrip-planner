# Roadtrip Planner Notes for Agents

## Running Tests
- `python -m pytest` (inside the repo root and using the `.venv` created via `python3 -m venv .venv` + `source .venv/bin/activate`)

## Code Style
- Follow existing Python conventions (PEP 8, short functions, descriptive dataclasses).
- Keep placeholders minimal; prefer raising descriptive errors rather than swallowing exceptions.
- Keep YAML data small and structured; use country codes as top-level keys.

## Architecture Overview
- `cli.py`: Typer-based entry point exposing planning options and debug/json modes.
- `app/models.py`: dataclasses for TripRequest, RouteSegment, DayPlan, CostBreakdown, etc.
- `app/apis/`: routing, geocoding, POI clients each with custom errors, caching, retries.
- `app/logic/`: segmentation, enrichment, costing, validation helpers.
- `app/itinerary_runner.py`: orchestrates geocoding, ORS routing, day labels, enrichment, costing, and validation.
- `app/render/markdown.py` + `app/serializers.py`: output Markdown or JSON depending on CLI flags.
- `data/`: baseline YAML files (fuel, costs, climate, foods) consumed via `app/data_loader.py`.

Add more detail as the project matures.
