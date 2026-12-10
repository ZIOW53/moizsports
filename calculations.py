from datetime import datetime
import math
from typing import Any, Dict, List, Optional, Tuple

import config


def calculate_total_seconds(hours: int, minutes: int, seconds: int) -> int:
    return (hours * 3600) + (minutes * 60) + seconds


def calculate_speed_kmh(distance_km: float, total_seconds: int) -> float:
    if distance_km <= 0 or total_seconds <= 0:
        return 0.0
    hours_total = total_seconds / 3600.0
    return round(distance_km / hours_total, 4)


def calculate_pace_min_per_km(distance_km: float, total_seconds: int) -> float:
    if distance_km <= 0 or total_seconds <= 0:
        return 0.0
    minutes_total = total_seconds / 60.0
    return round(minutes_total / distance_km, 4)


def parse_non_negative_int(raw_value: Any, field_name: str, errors: List[str]) -> int:
    text = str(raw_value).strip() if raw_value is not None else ""
    if text == "":
        return 0
    try:
        value = int(text)
    except ValueError:
        errors.append(f"{field_name} must be a whole number.")
        return 0
    if value < 0:
        errors.append(f"{field_name} cannot be negative.")
        return 0
    return value


def validate_and_parse_record(
    date_str: str,
    sport: str,
    distance_raw: Any,
    hours_raw: Any,
    minutes_raw: Any,
    seconds_raw: Any,
) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    errors: List[str] = []

    cleaned_date = (date_str or "").strip()
    if not cleaned_date:
        errors.append("Date is required.")
    else:
        try:
            parsed_date = datetime.strptime(cleaned_date, "%Y-%m-%d")
            if parsed_date.year < 1950 or parsed_date.year > 2100:
                errors.append("Date year must be between 1950 and 2100.")
        except ValueError:
            errors.append("Date must be a valid YYYY-MM-DD value.")

    cleaned_sport = (sport or "").strip()
    if cleaned_sport not in config.ALLOWED_SPORTS:
        allowed = ", ".join(config.ALLOWED_SPORTS)
        errors.append(f"Sport must be one of: {allowed}.")

    distance_km = 0.0
    distance_text = str(distance_raw).strip() if distance_raw is not None else ""
    if not distance_text:
        errors.append("Distance is required.")
    else:
        try:
            distance_km = float(distance_text)
            if math.isnan(distance_km) or math.isinf(distance_km):
                errors.append("Distance must be a valid number.")
            elif distance_km <= 0:
                errors.append("Distance must be greater than 0 km.")
            elif distance_km > 500:
                errors.append("Distance cannot exceed 500 km for a single session.")
        except ValueError:
            errors.append("Distance must be a valid number.")

    hours = parse_non_negative_int(hours_raw, "Hours", errors)
    minutes = parse_non_negative_int(minutes_raw, "Minutes", errors)
    seconds = parse_non_negative_int(seconds_raw, "Seconds", errors)

    if hours > 99:
        errors.append("Hours cannot exceed 99.")
    if minutes > 59:
        errors.append("Minutes must be between 0 and 59.")
    if seconds > 59:
        errors.append("Seconds must be between 0 and 59.")

    total_seconds = calculate_total_seconds(hours, minutes, seconds)
    if total_seconds <= 0:
        errors.append("Total time must be greater than 0 seconds.")

    if errors:
        return None, errors

    speed_kmh = calculate_speed_kmh(distance_km, total_seconds)
    pace_min_per_km = calculate_pace_min_per_km(distance_km, total_seconds)

    return (
        {
            "date": cleaned_date,
            "sport": cleaned_sport,
            "distance_km": round(distance_km, 4),
            "hours": hours,
            "minutes": minutes,
            "seconds": seconds,
            "total_seconds": total_seconds,
            "speed_kmh": speed_kmh,
            "pace_min_per_km": pace_min_per_km,
        },
        [],
    )


def format_duration(total_seconds: Any, time_format: str = "hms") -> str:
    if total_seconds is None:
        return "--"
    try:
        secs = int(round(float(total_seconds)))
    except (TypeError, ValueError):
        return "--"
    if secs < 0:
        return "--"

    hours, rem = divmod(secs, 3600)
    minutes, seconds = divmod(rem, 60)

    if time_format == "concise":
        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0 or hours > 0:
            parts.append(f"{minutes}m")
        parts.append(f"{seconds}s")
        return " ".join(parts)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def format_pace(pace_min_per_km: Any) -> str:
    if pace_min_per_km is None:
        return "--"
    try:
        val = float(pace_min_per_km)
    except (TypeError, ValueError):
        return "--"
    if math.isnan(val) or math.isinf(val) or val <= 0:
        return "--"

    total_secs = int(round(val * 60))
    mins, secs = divmod(total_secs, 60)
    return f"{mins}:{secs:02d} /km"


def format_number(value: Any, precision: int = 2) -> str:
    if value is None:
        return "--"
    try:
        val = float(value)
    except (TypeError, ValueError):
        return "--"
    if math.isnan(val) or math.isinf(val):
        return "--"
    return f"{val:.{int(precision)}f}"


def format_growth(pct: Any) -> str:
    if pct is None:
        return "N/A"
    try:
        val = float(pct)
    except (TypeError, ValueError):
        return "N/A"
    if math.isnan(val) or math.isinf(val):
        return "N/A"
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.1f}%"
