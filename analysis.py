from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def build_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(
            columns=[
                "id",
                "date",
                "sport",
                "distance_km",
                "hours",
                "minutes",
                "seconds",
                "total_seconds",
                "speed_kmh",
                "pace_min_per_km",
            ]
        )

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    numeric_cols = ["distance_km", "total_seconds", "speed_kmh", "pace_min_per_km"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return df


def filter_dataframe(
    df: pd.DataFrame,
    timeframe: str = "all",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    filtered = df.copy()
    latest_date = filtered["date"].max()

    if timeframe == "daily":
        cutoff = latest_date - pd.Timedelta(days=29)
        filtered = filtered[filtered["date"] >= cutoff]
    elif timeframe == "monthly":
        cutoff = latest_date - pd.DateOffset(months=12)
        filtered = filtered[filtered["date"] >= cutoff]
    elif timeframe == "custom":
        if start_date:
            parsed_start = pd.to_datetime(start_date, errors="coerce")
            if pd.notna(parsed_start):
                filtered = filtered[filtered["date"] >= parsed_start]
        if end_date:
            parsed_end = pd.to_datetime(end_date, errors="coerce")
            if pd.notna(parsed_end):
                filtered = filtered[filtered["date"] <= parsed_end]

    return filtered.sort_values("date").reset_index(drop=True)


def compute_dashboard_summary(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    df = build_dataframe(records)
    if df.empty:
        return {
            "has_data": False,
            "total_distance": 0.0,
            "total_sessions": 0,
            "total_time_seconds": 0,
            "avg_distance": 0.0,
            "avg_time_seconds": 0,
            "avg_speed_kmh": 0.0,
            "avg_pace_min_per_km": None,
            "best_performance": None,
            "latest_record": None,
            "distance_growth_pct": None,
        }

    total_distance = float(np.sum(df["distance_km"]))
    total_sessions = int(len(df))
    total_time_seconds = int(np.sum(df["total_seconds"]))
    avg_distance = float(np.mean(df["distance_km"]))
    avg_time_seconds = int(round(float(np.mean(df["total_seconds"]))))

    avg_speed_kmh = (
        (total_distance / (total_time_seconds / 3600.0))
        if total_time_seconds > 0
        else 0.0
    )
    avg_pace_min_per_km = (
        ((total_time_seconds / 60.0) / total_distance)
        if total_distance > 0
        else None
    )

    valid_pace_df = df[df["pace_min_per_km"] > 0]
    best_performance = None
    if not valid_pace_df.empty:
        best_idx = valid_pace_df["pace_min_per_km"].idxmin()
        best_row = valid_pace_df.loc[best_idx]
        best_performance = {
            "date": best_row["date"].strftime("%Y-%m-%d"),
            "sport": str(best_row["sport"]),
            "distance_km": float(best_row["distance_km"]),
            "total_seconds": int(best_row["total_seconds"]),
            "pace_min_per_km": float(best_row["pace_min_per_km"]),
            "speed_kmh": float(best_row["speed_kmh"]),
        }

    latest_row = df.iloc[-1]
    latest_record = {
        "date": latest_row["date"].strftime("%Y-%m-%d"),
        "sport": str(latest_row["sport"]),
        "distance_km": float(latest_row["distance_km"]),
        "total_seconds": int(latest_row["total_seconds"]),
        "pace_min_per_km": float(latest_row["pace_min_per_km"]),
        "speed_kmh": float(latest_row["speed_kmh"]),
    }

    # Month-over-month distance growth percentage
    monthly = compute_monthly_analysis(df)
    distance_growth_pct = None
    if len(monthly) >= 2:
        # monthly is sorted newest first
        distance_growth_pct = monthly[0]["growth_pct"]

    return {
        "has_data": True,
        "total_distance": total_distance,
        "total_sessions": total_sessions,
        "total_time_seconds": total_time_seconds,
        "avg_distance": avg_distance,
        "avg_time_seconds": avg_time_seconds,
        "avg_speed_kmh": avg_speed_kmh,
        "avg_pace_min_per_km": avg_pace_min_per_km,
        "best_performance": best_performance,
        "latest_record": latest_record,
        "distance_growth_pct": distance_growth_pct,
    }


def compute_daily_analysis(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if df.empty:
        return []

    daily = (
        df.groupby("date", as_index=False)
        .agg(
            sport=("sport", "first"),
            distance_km=("distance_km", "sum"),
            total_seconds=("total_seconds", "sum"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )

    daily["pace_min_per_km"] = np.where(
        daily["distance_km"] > 0,
        (daily["total_seconds"] / 60.0) / daily["distance_km"],
        np.nan,
    )
    daily["speed_kmh"] = np.where(
        daily["total_seconds"] > 0,
        daily["distance_km"] / (daily["total_seconds"] / 3600.0),
        0.0,
    )
    daily["distance_change_pct"] = daily["distance_km"].pct_change() * 100.0
    daily["pace_change_min"] = daily["pace_min_per_km"].diff()

    rows: List[Dict[str, Any]] = []
    for _, row in daily.sort_values("date", ascending=False).iterrows():
        rows.append(
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "sport": str(row["sport"]),
                "distance_km": float(row["distance_km"]),
                "total_seconds": int(row["total_seconds"]),
                "pace_min_per_km": (
                    float(row["pace_min_per_km"])
                    if pd.notna(row["pace_min_per_km"])
                    else None
                ),
                "speed_kmh": float(row["speed_kmh"]),
                "distance_change_pct": (
                    float(row["distance_change_pct"])
                    if pd.notna(row["distance_change_pct"])
                    else None
                ),
                "pace_change_min": (
                    float(row["pace_change_min"])
                    if pd.notna(row["pace_change_min"])
                    else None
                ),
            }
        )
    return rows


def compute_monthly_analysis(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if df.empty:
        return []

    temp = df.copy()
    temp["month"] = temp["date"].dt.to_period("M").astype(str)

    monthly = (
        temp.groupby("month", as_index=False)
        .agg(
            total_distance=("distance_km", "sum"),
            sessions=("id", "count"),
            avg_distance=("distance_km", "mean"),
            total_seconds=("total_seconds", "sum"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )

    monthly["avg_pace"] = np.where(
        monthly["total_distance"] > 0,
        (monthly["total_seconds"] / 60.0) / monthly["total_distance"],
        np.nan,
    )
    monthly["avg_speed"] = np.where(
        monthly["total_seconds"] > 0,
        monthly["total_distance"] / (monthly["total_seconds"] / 3600.0),
        0.0,
    )
    monthly["growth_pct"] = monthly["total_distance"].pct_change() * 100.0

    rows: List[Dict[str, Any]] = []
    for _, row in monthly.sort_values("month", ascending=False).iterrows():
        rows.append(
            {
                "month": str(row["month"]),
                "total_distance": float(row["total_distance"]),
                "sessions": int(row["sessions"]),
                "avg_distance": float(row["avg_distance"]),
                "total_seconds": int(row["total_seconds"]),
                "avg_pace": (
                    float(row["avg_pace"]) if pd.notna(row["avg_pace"]) else None
                ),
                "avg_speed": float(row["avg_speed"]),
                "growth_pct": (
                    float(row["growth_pct"]) if pd.notna(row["growth_pct"]) else None
                ),
            }
        )
    return rows


def compute_yearly_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    if df.empty:
        return {"rows": [], "best_year": None}

    temp = df.copy()
    temp["year"] = temp["date"].dt.year.astype(int)

    yearly = (
        temp.groupby("year", as_index=False)
        .agg(
            total_distance=("distance_km", "sum"),
            sessions=("id", "count"),
            avg_distance=("distance_km", "mean"),
            total_seconds=("total_seconds", "sum"),
        )
        .sort_values("year")
        .reset_index(drop=True)
    )

    yearly["avg_pace"] = np.where(
        yearly["total_distance"] > 0,
        (yearly["total_seconds"] / 60.0) / yearly["total_distance"],
        np.nan,
    )
    yearly["growth_pct"] = yearly["total_distance"].pct_change() * 100.0

    best_idx = yearly["total_distance"].idxmax()
    best_row = yearly.loc[best_idx]
    best_year = {
        "year": int(best_row["year"]),
        "total_distance": float(best_row["total_distance"]),
        "sessions": int(best_row["sessions"]),
        "avg_pace": (
            float(best_row["avg_pace"]) if pd.notna(best_row["avg_pace"]) else None
        ),
    }

    rows: List[Dict[str, Any]] = []
    for _, row in yearly.sort_values("year", ascending=False).iterrows():
        rows.append(
            {
                "year": int(row["year"]),
                "total_distance": float(row["total_distance"]),
                "sessions": int(row["sessions"]),
                "avg_distance": float(row["avg_distance"]),
                "total_seconds": int(row["total_seconds"]),
                "avg_pace": (
                    float(row["avg_pace"]) if pd.notna(row["avg_pace"]) else None
                ),
                "growth_pct": (
                    float(row["growth_pct"]) if pd.notna(row["growth_pct"]) else None
                ),
                "is_best": int(row["year"]) == best_year["year"],
            }
        )

    return {"rows": rows, "best_year": best_year}
