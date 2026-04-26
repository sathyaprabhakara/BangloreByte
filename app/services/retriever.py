from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

import httpx

from app.config import get_settings
from app.ingestion.events_fetcher import get_this_week_events
from app.ingestion.traffic_fetcher import get_congestion
from app.ingestion.weather_fetcher import fetch_weather, is_fresh, load_cached_weather
from app.models import SourceSnippet

IST = ZoneInfo("Asia/Kolkata")


class CityRetriever:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.weather_cache_path = Path("data/cache/weather.json")
        self.events_seed_path = Path("data/seeds/events.json")

    def fetch_context(
        self, question: str, locality: Optional[str] = None
    ) -> tuple[list[SourceSnippet], bool]:
        locality_hint = (locality or "Bangalore").strip()
        now_ist = datetime.now(IST)
        snippets: list[SourceSnippet] = []

        weather_data = self._get_weather_data()
        if weather_data:
            snippets.append(
                SourceSnippet(
                    title="Current weather in Bangalore",
                    source_type="weather_feed",
                    content=(
                        f"Temperature: {weather_data.get('temperature')} C, "
                        f"Feels like: {weather_data.get('feels_like')} C, "
                        f"Condition: {weather_data.get('condition')}, "
                        f"Humidity: {weather_data.get('humidity')}%. "
                        f"Fetched at: {weather_data.get('fetched_at')}."
                    ),
                )
            )

        traffic_data = get_congestion(locality_hint, now_ist)
        snippets.append(
            SourceSnippet(
                title=f"Traffic heuristic for {locality_hint}",
                source_type="traffic_heuristic",
                content=(
                    f"Locality: {locality_hint}. "
                    f"Congestion level: {traffic_data['congestion_level']}. "
                    f"{traffic_data['message']} "
                    f"Evaluated at: {traffic_data['fetched_at']}."
                ),
            )
        )

        events_data = get_this_week_events(self.events_seed_path, now_ist=now_ist)
        if events_data["events"]:
            event_lines = [
                f"{event['title']} ({event['locality']}) at {event['event_at']}"
                for event in events_data["events"][:6]
            ]
            snippets.append(
                SourceSnippet(
                    title="This week's Bangalore tech events",
                    source_type="events_feed",
                    content=(
                        f"Week window: {events_data['week_start']} to {events_data['week_end']}. "
                        + " | ".join(event_lines)
                    ),
                )
            )

        locality_matched = self._is_locality_covered(locality_hint)
        return snippets, locality_matched

    def get_sources_status(self, locality: Optional[str]) -> dict[str, dict[str, Any]]:
        now_ist = datetime.now(IST)

        weather_data = load_cached_weather(self.weather_cache_path)
        weather_chunks = 1 if weather_data else 0
        weather_last = weather_data.get("fetched_at") if weather_data else None
        weather_stale = not bool(weather_data and is_fresh(weather_data, max_age_seconds=3600))

        traffic_data = get_congestion(locality or "Bangalore", now_ist)
        events_data = get_this_week_events(self.events_seed_path, now_ist=now_ist)

        return {
            "weather_feed": {
                "last_fetched": weather_last,
                "chunks_available": weather_chunks,
                "stale": weather_stale,
            },
            "traffic_heuristic": {
                "last_fetched": traffic_data["fetched_at"],
                "chunks_available": 1,
                "stale": False,
            },
            "events_feed": {
                "last_fetched": events_data["fetched_at"],
                "chunks_available": len(events_data["events"]),
                "stale": False,
            },
        }

    def _get_weather_data(self) -> Optional[dict[str, Any]]:
        cached = load_cached_weather(self.weather_cache_path)
        if cached and is_fresh(cached, max_age_seconds=3600):
            return cached

        api_key = self.settings.openweather_api_key.strip()
        if not api_key:
            return cached

        try:
            return fetch_weather(
                api_key=api_key,
                city=self.settings.openweather_city,
                cache_path=self.weather_cache_path,
            )
        except (httpx.HTTPError, ValueError):
            return cached

    def _is_locality_covered(self, locality: str) -> bool:
        locality_normalized = locality.strip().lower()
        if not locality_normalized or locality_normalized == "bangalore":
            return True

        if locality_normalized in {"silk board", "outer ring road", "orr"}:
            return True

        events_data = get_this_week_events(self.events_seed_path, now_ist=datetime.now(IST))
        event_localities = {item["locality"].strip().lower() for item in events_data["events"]}
        return locality_normalized in event_localities
