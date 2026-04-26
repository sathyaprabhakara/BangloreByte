import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx

OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_cached_weather(cache_path: Path) -> Optional[dict[str, Any]]:
    if not cache_path.exists():
        return None
    try:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def is_fresh(weather_doc: dict[str, Any], max_age_seconds: int = 3600) -> bool:
    fetched_at = weather_doc.get("fetched_at")
    if not fetched_at:
        return False
    try:
        fetched_dt = datetime.fromisoformat(fetched_at)
    except ValueError:
        return False
    age_seconds = (datetime.now(timezone.utc) - fetched_dt).total_seconds()
    return age_seconds <= max_age_seconds


def fetch_weather(
    api_key: str,
    city: str,
    cache_path: Path,
) -> dict[str, Any]:
    if not api_key:
        raise ValueError("OPENWEATHER_API_KEY is missing.")

    with httpx.Client(timeout=12) as client:
        response = client.get(
            OPENWEATHER_URL,
            params={"q": city, "appid": api_key, "units": "metric"},
        )
    response.raise_for_status()
    payload = response.json()

    normalized = {
        "city": payload.get("name", city),
        "temperature": payload.get("main", {}).get("temp"),
        "condition": (payload.get("weather") or [{}])[0].get("description"),
        "humidity": payload.get("main", {}).get("humidity"),
        "feels_like": payload.get("main", {}).get("feels_like"),
        "fetched_at": _utc_now_iso(),
    }

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    return normalized
