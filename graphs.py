import os
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config


def _palette(theme: str) -> Dict[str, str]:
    if theme == "dark":
        return {
            "bg": "#181818",
            "fg": "#f5f5f5",
            "muted": "#b0b0b0",
            "grid": "#383838",
            "bar": "#d4d4d4",
            "bar_highlight": "#ffffff",
            "forecast": "#60a5fa",
            "band": "#60a5fa",
        }
    return {
        "bg": "#ffffff",
        "fg": "#111111",
        "muted": "#525252",
        "grid": "#d4d4d4",
        "bar": "#262626",
        "bar_highlight": "#111111",
        "forecast": "#2563eb",
        "band": "#93c5fd",
    }


def _style_axis(ax: plt.Axes, fig: plt.Figure, theme: str, show_gridlines: bool) -> Dict[str, str]:
    colors = _palette(theme)
    fig.patch.set_facecolor(colors["bg"])
    ax.set_facecolor(colors["bg"])

    ax.tick_params(colors=colors["fg"], labelsize=9)
    ax.xaxis.label.set_color(colors["fg"])
    ax.yaxis.label.set_color(colors["fg"])
    ax.title.set_color(colors["fg"])

    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(colors["fg"])
        ax.spines[spine].set_linewidth(1.1)

    if show_gridlines:
        ax.grid(True, linestyle="--", linewidth=0.7, alpha=0.65, color=colors["grid"])
        ax.set_axisbelow(True)
    else:
        ax.grid(False)

    return colors


def _save_fig(fig: plt.Figure, filename: str) -> str:
    os.makedirs(config.GRAPHS_DIR, exist_ok=True)
    full_path = os.path.join(config.GRAPHS_DIR, filename)
    fig.tight_layout()
    fig.savefig(full_path, dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)
    return filename


def _format_date_axis(ax: plt.Axes, count: int) -> None:
    locator = mdates.AutoDateLocator(minticks=3, maxticks=min(8, max(3, count)))
    formatter = mdates.ConciseDateFormatter(locator)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)


def generate_all_graphs(
    df: pd.DataFrame,
    daily_rows: List[Dict[str, Any]],
    monthly_rows: List[Dict[str, Any]],
    yearly_rows: List[Dict[str, Any]],
    predictions: Dict[str, Any],
    settings: Dict[str, Any],
) -> Dict[str, Optional[str]]:
    theme = settings.get("theme", "light")
    show_gridlines = bool(settings.get("show_gridlines", 1))

    result: Dict[str, Optional[str]] = {
        "distance_over_time": None,
        "time_over_time": None,
        "pace_over_time": None,
        "daily_performance": None,
        "monthly_comparison": None,
        "yearly_comparison": None,
        "historical_vs_prediction": None,
    }

    if not df.empty:
        dates = df["date"]

        # 1. Distance Over Time
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        ax.plot(
            dates,
            df["distance_km"],
            color=colors["fg"],
            linewidth=2.0,
            marker="o",
            markersize=5,
        )
        ax.set_title("Distance Over Time", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Date")
        ax.set_ylabel("Distance (km)")
        ax.set_ylim(bottom=0)
        _format_date_axis(ax, len(df))
        result["distance_over_time"] = _save_fig(fig, "distance_over_time.png")

        # 2. Time Over Time (Minutes)
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        duration_mins = df["total_seconds"] / 60.0
        ax.plot(
            dates,
            duration_mins,
            color=colors["fg"],
            linewidth=2.0,
            marker="s",
            markersize=5,
        )
        ax.set_title("Training Time Over Time", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Date")
        ax.set_ylabel("Duration (minutes)")
        ax.set_ylim(bottom=0)
        _format_date_axis(ax, len(df))
        result["time_over_time"] = _save_fig(fig, "time_over_time.png")

        # 3. Average Pace Over Time
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        ax.plot(
            dates,
            df["pace_min_per_km"],
            color=colors["fg"],
            linewidth=2.0,
            marker="o",
            markersize=5,
        )
        ax.set_title(
            "Average Pace Over Time (Lower = Faster)",
            fontsize=12,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("Date")
        ax.set_ylabel("Pace (min/km)")
        ax.set_ylim(bottom=0)
        _format_date_axis(ax, len(df))
        result["pace_over_time"] = _save_fig(fig, "pace_over_time.png")

    # 4. Daily Performance Graph (Last 15 logged days in filtered range)
    if daily_rows:
        daily_chron = list(reversed(daily_rows))[-15:]
        labels = [r["date"][5:] for r in daily_chron]
        dists = [r["distance_km"] for r in daily_chron]
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        bars = ax.bar(labels, dists, color=colors["bar"], edgecolor=colors["fg"], linewidth=0.8)
        ax.set_title("Daily Performance (Recent Sessions)", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Date (MM-DD)")
        ax.set_ylabel("Distance (km)")
        ax.set_ylim(bottom=0, top=max(dists) * 1.18 if dists else 1)
        plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
        for bar, val in zip(bars, dists):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height(),
                f"{val:.1f}",
                ha="center",
                va="bottom",
                fontsize=8,
                color=colors["fg"],
            )
        result["daily_performance"] = _save_fig(fig, "daily_performance.png")

    # 5. Monthly Performance Comparison
    if monthly_rows:
        monthly_chron = list(reversed(monthly_rows))[-12:]
        labels = [r["month"] for r in monthly_chron]
        dists = [r["total_distance"] for r in monthly_chron]
        sessions = [r["sessions"] for r in monthly_chron]

        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        bars = ax.bar(labels, dists, color=colors["bar"], edgecolor=colors["fg"], linewidth=0.8)
        ax.set_title("Monthly Performance Comparison", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Month")
        ax.set_ylabel("Total Distance (km)")
        ax.set_ylim(bottom=0, top=max(dists) * 1.2 if dists else 1)
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
        for bar, val, count in zip(bars, dists, sessions):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height(),
                f"{val:.1f} km\n({count})",
                ha="center",
                va="bottom",
                fontsize=7.5,
                color=colors["fg"],
            )
        result["monthly_comparison"] = _save_fig(fig, "monthly_comparison.png")

    # 6. Yearly Performance Comparison
    if yearly_rows:
        yearly_chron = list(reversed(yearly_rows))
        labels = [str(r["year"]) for r in yearly_chron]
        dists = [r["total_distance"] for r in yearly_chron]
        bar_colors = [
            _palette(theme)["bar_highlight"] if r.get("is_best") else _palette(theme)["muted"]
            for r in yearly_chron
        ]

        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        colors = _style_axis(ax, fig, theme, show_gridlines)
        bars = ax.bar(labels, dists, color=bar_colors, edgecolor=colors["fg"], linewidth=1.0, width=0.5)
        ax.set_title("Yearly Performance Comparison", fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Year")
        ax.set_ylabel("Total Distance (km)")
        ax.set_ylim(bottom=0, top=max(dists) * 1.2 if dists else 1)
        for bar, val, row in zip(bars, dists, yearly_chron):
            tag = " ★" if row.get("is_best") else ""
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height(),
                f"{val:.1f} km{tag}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold" if row.get("is_best") else "normal",
                color=colors["fg"],
            )
        result["yearly_comparison"] = _save_fig(fig, "yearly_comparison.png")

    # 7. Historical Progress vs Future Prediction
    if predictions.get("sufficient_data"):
        hist = predictions["historical_monthly"]
        preds = predictions["monthly_predictions"]

        hist_labels = [h["month"] for h in hist]
        hist_vals = [h["total_distance"] for h in hist]
        pred_labels = [p["month"] for p in preds]
        pred_vals = [p["predicted_distance_km"] for p in preds]
        low_vals = [p["lower_bound_km"] for p in preds]
        high_vals = [p["upper_bound_km"] for p in preds]

        all_labels = hist_labels + pred_labels
        hist_x = np.arange(len(hist_labels))
        pred_x = np.arange(len(hist_labels), len(all_labels))

        fig, ax = plt.subplots(figsize=(8.5, 4.2))
        colors = _style_axis(ax, fig, theme, show_gridlines)

        ax.plot(
            hist_x,
            hist_vals,
            color=colors["fg"],
            linewidth=2.2,
            marker="o",
            markersize=5.5,
            label="Historical Actual (km)",
        )

        # Bridge line from last actual point into dashed forecast
        bridge_x = np.concatenate(([hist_x[-1]], pred_x))
        bridge_y = np.concatenate(([hist_vals[-1]], pred_vals))
        ax.plot(
            bridge_x,
            bridge_y,
            color=colors["forecast"],
            linewidth=2.2,
            linestyle="--",
            marker="D",
            markersize=5.5,
            label="Estimated Forecast (km)",
        )

        ax.fill_between(
            pred_x,
            low_vals,
            high_vals,
            color=colors["band"],
            alpha=0.22,
            label="Estimate Range",
        )

        ax.axvline(
            x=hist_x[-1] + 0.5,
            color=colors["muted"],
            linestyle=":",
            linewidth=1.2,
        )

        sport_title = predictions.get("sport_label", "All")
        ax.set_title(
            f"Historical Progress vs. Statistical Forecast ({sport_title})",
            fontsize=12,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("Month")
        ax.set_ylabel("Monthly Distance (km)")
        ax.set_xticks(np.arange(len(all_labels)))
        ax.set_xticklabels(all_labels, rotation=30, ha="right")
        max_y = max(max(hist_vals), max(high_vals)) if hist_vals and high_vals else 10.0
        ax.set_ylim(bottom=0, top=max_y * 1.28)

        legend = ax.legend(frameon=True, facecolor=colors["bg"], edgecolor=colors["grid"])
        for text in legend.get_texts():
            text.set_color(colors["fg"])

        result["historical_vs_prediction"] = _save_fig(
            fig, "historical_vs_prediction.png"
        )

    return result
