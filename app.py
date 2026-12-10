import csv
import io
import math
import sqlite3
import time
from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

import analysis
import calculations
import config
import database
import graphs
import prediction

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# Ensure persistent SQLite tables and graphs folder exist on startup
database.init_db()


@app.context_processor
def inject_globals():
    settings = database.get_settings()
    return {
        "app_name": config.APP_NAME,
        "developer_name": config.DEVELOPER_NAME,
        "allowed_sports": config.ALLOWED_SPORTS,
        "settings": settings,
        "fmt_duration": lambda sec: calculations.format_duration(
            sec, settings["time_format"]
        ),
        "fmt_pace": calculations.format_pace,
        "fmt_num": lambda val: calculations.format_number(
            val, settings["decimal_precision"]
        ),
        "fmt_growth": calculations.format_growth,
    }


def _clean_sport_filter(raw_sport: str) -> str:
    if raw_sport in config.ALLOWED_SPORTS:
        return raw_sport
    return "All"


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        date_str = request.form.get("date", "")
        sport = request.form.get("sport", "")
        distance_raw = request.form.get("distance_km", "")
        hours_raw = request.form.get("hours", "0")
        minutes_raw = request.form.get("minutes", "0")
        seconds_raw = request.form.get("seconds", "0")

        parsed, errors = calculations.validate_and_parse_record(
            date_str=date_str,
            sport=sport,
            distance_raw=distance_raw,
            hours_raw=hours_raw,
            minutes_raw=minutes_raw,
            seconds_raw=seconds_raw,
        )

        if errors:
            for err in errors:
                flash(err, "error")
            return redirect(url_for("home"))

        existing = database.get_record_by_date(parsed["date"])
        if existing:
            flash(
                f"A session already exists for {parsed['date']} ({existing['sport']}). "
                f"MOIZSPORTS stores one session per date—use Edit to update it.",
                "warning",
            )
            return redirect(url_for("edit_record", record_id=existing["id"]))

        try:
            database.add_record(parsed)
            flash(
                f"Added {parsed['sport']} record for {parsed['date']} "
                f"({parsed['distance_km']} km).",
                "success",
            )
        except sqlite3.IntegrityError:
            flash("A session already exists for that date.", "error")

        return redirect(url_for("home"))

    settings = database.get_settings()
    sport_filter = _clean_sport_filter(request.args.get("sport", "All"))
    search_date = request.args.get("search_date", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1

    # Summary KPIs reflect the selected sport (or All sports)
    summary_records = database.get_records(
        sport=None if sport_filter == "All" else sport_filter
    )
    summary = analysis.compute_dashboard_summary(summary_records)

    # Filtered table records
    filtered_records = database.get_records(
        sport=None if sport_filter == "All" else sport_filter,
        search_date=search_date or None,
        start_date=start_date or None,
        end_date=end_date or None,
        order_desc=True,
    )

    per_page = settings["rows_per_page"]
    total_filtered = len(filtered_records)
    total_pages = max(1, math.ceil(total_filtered / per_page))
    page = min(page, total_pages)
    start_idx = (page - 1) * per_page
    page_records = filtered_records[start_idx : start_idx + per_page]

    return render_template(
        "index.html",
        active_page="home",
        summary=summary,
        records=page_records,
        total_filtered=total_filtered,
        page=page,
        total_pages=total_pages,
        sport_filter=sport_filter,
        search_date=search_date,
        start_date=start_date,
        end_date=end_date,
    )


@app.route("/edit/<int:record_id>", methods=["GET", "POST"])
def edit_record(record_id: int):
    record = database.get_record_by_id(record_id)
    if record is None:
        flash("Performance record not found.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        parsed, errors = calculations.validate_and_parse_record(
            date_str=request.form.get("date", ""),
            sport=request.form.get("sport", ""),
            distance_raw=request.form.get("distance_km", ""),
            hours_raw=request.form.get("hours", "0"),
            minutes_raw=request.form.get("minutes", "0"),
            seconds_raw=request.form.get("seconds", "0"),
        )

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template("edit.html", active_page="home", record=record)

        conflict = database.get_record_by_date(parsed["date"])
        if conflict and conflict["id"] != record_id:
            flash(
                f"Another session already exists on {parsed['date']}. "
                f"Choose a different date or edit that session directly.",
                "error",
            )
            return render_template("edit.html", active_page="home", record=record)

        database.update_record(record_id, parsed)
        flash(f"Updated record for {parsed['date']}.", "success")
        return redirect(url_for("home"))

    return render_template("edit.html", active_page="home", record=record)


@app.route("/delete/<int:record_id>", methods=["POST"])
def delete_record(record_id: int):
    deleted = database.delete_record(record_id)
    if deleted:
        flash("Performance record deleted.", "info")
    else:
        flash("Record not found or already deleted.", "error")
    return redirect(url_for("home"))


@app.route("/export-csv")
def export_csv():
    sport_filter = _clean_sport_filter(request.args.get("sport", "All"))
    search_date = request.args.get("search_date", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    records = database.get_records(
        sport=None if sport_filter == "All" else sport_filter,
        search_date=search_date or None,
        start_date=start_date or None,
        end_date=end_date or None,
        order_desc=False,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Date",
            "Sport",
            "Distance (km)",
            "Hours",
            "Minutes",
            "Seconds",
            "Total Seconds",
            "Average Speed (km/h)",
            "Pace (min/km)",
        ]
    )
    for rec in records:
        writer.writerow(
            [
                rec["id"],
                rec["date"],
                rec["sport"],
                rec["distance_km"],
                rec["hours"],
                rec["minutes"],
                rec["seconds"],
                rec["total_seconds"],
                round(rec["speed_kmh"], 3),
                round(rec["pace_min_per_km"], 3),
            ]
        )

    csv_content = output.getvalue()
    output.close()

    filename = f"moizsports_records_{sport_filter.lower()}.csv"
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.route("/analysis")
def analysis_page():
    settings = database.get_settings()
    sport_filter = _clean_sport_filter(request.args.get("sport", "All"))
    timeframe = request.args.get("timeframe", "all")
    if timeframe not in ("all", "daily", "monthly", "yearly", "custom"):
        timeframe = "all"

    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    all_sport_records = database.get_records(
        sport=None if sport_filter == "All" else sport_filter,
        order_desc=False,
    )

    full_df = analysis.build_dataframe(all_sport_records)
    filtered_df = analysis.filter_dataframe(
        full_df,
        timeframe=timeframe,
        start_date=start_date or None,
        end_date=end_date or None,
    )

    daily_rows = analysis.compute_daily_analysis(filtered_df)
    monthly_rows = analysis.compute_monthly_analysis(filtered_df)
    yearly_data = analysis.compute_yearly_analysis(filtered_df)

    # Predictions always use full historical records for the chosen prediction sport
    # so short custom graph filters do not starve the forecast model.
    pred_sport = request.args.get("pred_sport", "")
    if pred_sport not in config.ALLOWED_SPORTS:
        if sport_filter in config.ALLOWED_SPORTS:
            pred_sport = sport_filter
        else:
            # Default to whichever sport has more records, or Running if empty
            running_count = len(database.get_records(sport="Running"))
            swimming_count = len(database.get_records(sport="Swimming"))
            pred_sport = "Swimming" if swimming_count > running_count else "Running"

    pred_records = database.get_records(sport=pred_sport, order_desc=False)
    predictions = prediction.generate_predictions(pred_records, sport_label=pred_sport)

    chart_files = graphs.generate_all_graphs(
        df=filtered_df,
        daily_rows=daily_rows,
        monthly_rows=monthly_rows,
        yearly_rows=yearly_data["rows"],
        predictions=predictions,
        settings=settings,
    )

    cache_buster = int(time.time() * 1000)

    return render_template(
        "analysis.html",
        active_page="analysis",
        sport_filter=sport_filter,
        timeframe=timeframe,
        start_date=start_date,
        end_date=end_date,
        pred_sport=pred_sport,
        has_records=not filtered_df.empty,
        daily_rows=daily_rows,
        monthly_rows=monthly_rows,
        yearly_rows=yearly_data["rows"],
        best_year=yearly_data["best_year"],
        predictions=predictions,
        chart_files=chart_files,
        cache_buster=cache_buster,
    )


@app.route("/mode", methods=["GET", "POST"])
def mode():
    if request.method == "POST":
        action = request.form.get("action", "save")

        if action == "reset":
            database.update_settings(config.DEFAULT_SETTINGS)
            flash("Preferences reset to defaults and saved.", "info")
            return redirect(url_for("mode"))

        theme = request.form.get("theme", "light")
        time_format = request.form.get("time_format", "hms")
        decimal_precision = request.form.get("decimal_precision", "2")
        rows_per_page = request.form.get("rows_per_page", "10")
        show_gridlines = 1 if request.form.get("show_gridlines") == "1" else 0

        if theme not in ("light", "dark"):
            theme = "light"
        if time_format not in ("hms", "concise"):
            time_format = "hms"
        if decimal_precision not in ("1", "2", "3"):
            decimal_precision = "2"
        if rows_per_page not in ("10", "25", "50"):
            rows_per_page = "10"

        database.update_settings(
            {
                "theme": theme,
                "time_format": time_format,
                "decimal_precision": int(decimal_precision),
                "rows_per_page": int(rows_per_page),
                "show_gridlines": show_gridlines,
            }
        )
        flash("Preferences saved permanently.", "success")
        return redirect(url_for("mode"))

    return render_template("mode.html", active_page="mode")


@app.route("/about")
def about():
    return render_template("about.html", active_page="about")


@app.route("/connect")
def connect():
    return render_template(
        "connect.html",
        active_page="connect",
        connect_links=config.CONNECT_LINKS,
    )


if __name__ == "__main__":
    app.run(debug=True)
