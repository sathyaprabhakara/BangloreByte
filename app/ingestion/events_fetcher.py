import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def _week_start(now_ist: datetime) -> datetime:
    start = now_ist - timedelta(days=now_ist.weekday())
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


def _build_event_datetime(
    week_start: datetime, weekday: int, clock: str, tz: ZoneInfo
) -> datetime:
    hour, minute = [int(part) for part in clock.split(":", 1)]
    return (week_start + timedelta(days=weekday)).replace(
        hour=hour,
        minute=minute,
        second=0,
        microsecond=0,
        tzinfo=tz,
    )


def get_this_week_events(
    seeds_path: Path,
    now_ist: Optional[datetime] = None,
) -> dict[str, Any]:
    now = now_ist or datetime.now(IST)

    
    start = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    end = start + timedelta(days=7)

    seeds = json.loads(seeds_path.read_text(encoding="utf-8"))
    weekly_events: list[dict[str, Any]] = []

    for item in seeds:
        
        try:
            seed_wd = int(item["weekday"]) % 7
        except Exception:
            continue

        
        try:
            hour, minute = [int(part) for part in item["time"].split(":", 1)]
        except Exception:
            continue

        
        for offset in range(0, 7):
            candidate_date = (start + timedelta(days=offset))
            if candidate_date.weekday() != seed_wd:
                continue

            event_dt = candidate_date.replace(
                hour=hour, minute=minute, second=0, microsecond=0, tzinfo=IST
            )

            
            if event_dt > now and start <= event_dt < end:
                weekly_events.append(
                    {
                        "title": item.get("title", ""),
                        "organizer": item.get("organizer", ""),
                        "locality": item.get("locality", ""),
                        "event_at": event_dt.isoformat(),
                        "url": item.get("url", ""),
                    }
                )

            break

    return {
        "week_start": start.date().isoformat(),
        "week_end": (end - timedelta(days=1)).date().isoformat(),
        "events": sorted(weekly_events, key=lambda event: event["event_at"]),
        "fetched_at": now.isoformat(),
    }
