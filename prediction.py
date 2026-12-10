from typing import Any, Dict, List

import numpy as np
import pandas as pd

import analysis

MIN_SESSIONS_REQUIRED = 4
MIN_MONTHS_REQUIRED = 2


def _future_month_labels(last_month_str: str, count: int = 3) -> List[str]:
    period = pd.Period(last_month_str, freq="M")
    return [str(period + step) for step in range(1, count + 1)]


def _pace_bounds_for_sport(sport_label: str) -> tuple:
    if sport_label == "Running":
        return (2.75, 18.0)
    if sport_label == "Swimming":
        return (10.0, 60.0)
    return (2.75, 60.0)


def generate_predictions(
    records: List[Dict[str, Any]],
    sport_label: str = "All",
) -> Dict[str, Any]:
    df = analysis.build_dataframe(records)
    total_sessions = int(len(df))

    methodology = (
        "Monthly totals and weighted average pace are analyzed using Ordinary Least Squares "
        "linear regression (NumPy) blended with your recent 3-month moving average. "
        "Projections are constrained within realistic physiological and volume bounds "
        "to avoid impossible paces or negative distances. All values are statistical estimates, "
        "not guaranteed results."
    )

    if df.empty:
        return {
            "sufficient_data": False,
            "sport_label": sport_label,
            "mixed_sports_warning": False,
            "warning_message": (
                f"No {sport_label} records found yet. Add at least {MIN_SESSIONS_REQUIRED} sessions "
                f"across {MIN_MONTHS_REQUIRED} different months to generate statistical estimates."
            ),
            "methodology": methodology,
            "historical_monthly": [],
            "monthly_predictions": [],
        }

    unique_sports = sorted(df["sport"].unique().tolist())
    mixed_sports_warning = len(unique_sports) > 1

    monthly_desc = analysis.compute_monthly_analysis(df)
    monthly_chron = list(reversed(monthly_desc))
    num_months = len(monthly_chron)

    if total_sessions < MIN_SESSIONS_REQUIRED or num_months < MIN_MONTHS_REQUIRED:
        needed_sessions = max(0, MIN_SESSIONS_REQUIRED - total_sessions)
        needed_months = max(0, MIN_MONTHS_REQUIRED - num_months)
        return {
            "sufficient_data": False,
            "sport_label": sport_label,
            "mixed_sports_warning": mixed_sports_warning,
            "warning_message": (
                f"Insufficient historical data for reliable forecasting ({total_sessions} session(s) "
                f"across {num_months} month(s)). Log at least {MIN_SESSIONS_REQUIRED} sessions spanning "
                f"{MIN_MONTHS_REQUIRED} distinct months "
                f"(need {needed_sessions} more session(s) and {needed_months} more month(s))."
            ),
            "methodology": methodology,
            "historical_monthly": monthly_chron,
            "monthly_predictions": [],
        }

    x = np.arange(num_months, dtype=float)
    distances = np.array([m["total_distance"] for m in monthly_chron], dtype=float)
    paces = np.array(
        [m["avg_pace"] if m["avg_pace"] is not None else np.nan for m in monthly_chron],
        dtype=float,
    )

    # Linear regression slope + intercept for distance
    dist_slope, dist_intercept = np.polyfit(x, distances, 1)

    # Blend conservatively with recent moving average when history is short (< 6 months)
    recent_window = min(3, num_months)
    recent_dist_avg = float(np.mean(distances[-recent_window:]))
    trend_weight = min(0.8, 0.35 + (num_months * 0.08))

    # Realistic volume clamp: avoid runaway spikes or negative values
    min_dist_floor = max(0.5, float(np.min(distances)) * 0.5)
    max_dist_cap = max(float(np.max(distances)), recent_dist_avg) * 1.4

    # Historical residual standard deviation for uncertainty band
    fitted_dist = dist_slope * x + dist_intercept
    residuals = distances - fitted_dist
    dist_std = float(np.std(residuals)) if num_months >= 3 else recent_dist_avg * 0.12
    dist_band_base = max(dist_std, recent_dist_avg * 0.08)

    # Pace regression (handle any NaN safely)
    valid_pace_mask = ~np.isnan(paces)
    if np.sum(valid_pace_mask) >= 2:
        pace_slope, pace_intercept = np.polyfit(
            x[valid_pace_mask], paces[valid_pace_mask], 1
        )
        recent_pace_avg = float(np.mean(paces[valid_pace_mask][-recent_window:]))
    else:
        pace_slope = 0.0
        recent_pace_avg = (
            float(paces[valid_pace_mask][-1]) if np.any(valid_pace_mask) else 6.0
        )
        pace_intercept = recent_pace_avg

    # Cap monthly pace slope to +/- 4% of recent pace per month to stay realistic
    max_pace_step = recent_pace_avg * 0.04
    clamped_pace_slope = float(np.clip(pace_slope, -max_pace_step, max_pace_step))
    pace_min_bound, pace_max_bound = _pace_bounds_for_sport(sport_label)

    future_labels = _future_month_labels(monthly_chron[-1]["month"], count=3)
    monthly_predictions: List[Dict[str, Any]] = []

    for step, month_label in enumerate(future_labels, start=1):
        future_x = float(num_months - 1 + step)
        reg_dist = dist_slope * future_x + dist_intercept
        blended_dist = (trend_weight * reg_dist) + (
            (1.0 - trend_weight) * recent_dist_avg
        )
        pred_dist = float(np.clip(blended_dist, min_dist_floor, max_dist_cap))

        band_width = dist_band_base * (1.0 + 0.25 * (step - 1))
        lower_km = max(0.5, pred_dist - band_width)
        upper_km = pred_dist + band_width

        raw_pace = recent_pace_avg + (clamped_pace_slope * step)
        # Keep within +/- 15% of recent average and physiological bounds
        pace_low = max(pace_min_bound, recent_pace_avg * 0.85)
        pace_high = min(pace_max_bound, recent_pace_avg * 1.15)
        pred_pace = float(np.clip(raw_pace, pace_low, pace_high))

        monthly_predictions.append(
            {
                "month": month_label,
                "predicted_distance_km": round(pred_dist, 2),
                "lower_bound_km": round(lower_km, 2),
                "upper_bound_km": round(upper_km, 2),
                "predicted_pace_min_per_km": round(pred_pace, 3),
            }
        )

    next_month_distance = monthly_predictions[0]["predicted_distance_km"]
    next_3_months_distance = round(
        sum(p["predicted_distance_km"] for p in monthly_predictions), 2
    )
    estimated_future_pace = monthly_predictions[0]["predicted_pace_min_per_km"]

    last_actual_distance = float(distances[-1])
    expected_growth_pct = (
        ((next_month_distance - last_actual_distance) / last_actual_distance) * 100.0
        if last_actual_distance > 0
        else 0.0
    )

    return {
        "sufficient_data": True,
        "sport_label": sport_label,
        "mixed_sports_warning": mixed_sports_warning,
        "warning_message": None,
        "methodology": methodology,
        "sessions_analyzed": total_sessions,
        "months_analyzed": num_months,
        "next_month_distance_km": next_month_distance,
        "next_3_months_distance_km": next_3_months_distance,
        "estimated_future_pace": estimated_future_pace,
        "expected_growth_pct": round(expected_growth_pct, 1),
        "historical_monthly": monthly_chron,
        "monthly_predictions": monthly_predictions,
    }
