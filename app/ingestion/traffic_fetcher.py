from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

ORR_SILKBOARD_CORRIDOR = {
    "silk board",
    "hsr",
    "marathahalli",
    "bellandur",
    "kadubeesanahalli",
    "ecosurround",
    "koramangala",
    "sarjapur road",
    "outer ring road",
    "orr",
}


def _is_weekend(now_ist: datetime) -> bool:
    return now_ist.weekday() >= 5


def _within_hour_range(now_ist: datetime, start_hour: int, end_hour: int) -> bool:
    return start_hour <= now_ist.hour < end_hour


def get_congestion(
    locality: str, current_ist_time: Optional[datetime] = None
) -> dict[str, str]:
    now_ist = current_ist_time or datetime.now(IST)
    locality_normalized = (locality or "bangalore").strip().lower()
    is_corridor = any(token in locality_normalized for token in ORR_SILKBOARD_CORRIDOR)
    weekday = now_ist.weekday()  # Monday=0, Friday=4

    
    if weekday == 4 and _within_hour_range(now_ist, 17, 22) and is_corridor:
        return {
            "congestion_level": "critical",
            "message": "Friday evening - expect 45+ min delays on ORR/Silk Board corridor.",
            "fetched_at": now_ist.isoformat(),
        }

    
    if _is_weekend(now_ist) and now_ist.hour < 12:
        return {
            "congestion_level": "low",
            "message": "Weekend morning - roads are generally light with faster cross-city travel.",
            "fetched_at": now_ist.isoformat(),
        }

    is_weekday = weekday < 5
    in_morning_peak = _within_hour_range(now_ist, 8, 10)
    in_evening_peak = _within_hour_range(now_ist, 18, 21)

    if is_weekday and (in_morning_peak or in_evening_peak):
        if is_corridor and in_evening_peak:
            level = "critical"
            message = "Peak office commute - ORR corridor is likely heavily backlogged."
        else:
            level = "high"
            message = "Peak commute window - expect slow movement near office hubs."
    elif is_weekday and _within_hour_range(now_ist, 10, 18):
        level = "medium"
        message = "Midday weekday traffic - steady congestion on major junctions."
    else:
        level = "low"
        message = "Non-peak window - traffic is usually manageable."

    return {
        "congestion_level": level,
        "message": message,
        "fetched_at": now_ist.isoformat(),
    }
