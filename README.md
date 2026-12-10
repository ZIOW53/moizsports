# MOIZSPORTS — Sports Performance Tracker & Analytics Dashboard

A local, full-stack personal sports performance tracking web application built for **Running** and **Swimming**.

- **Developer:** Moiz
- **Backend:** Python, Flask
- **Data Analysis & Visualization:** Pandas, NumPy, Matplotlib
- **Database:** SQLite (`database/sports.db`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript

---

## Features

- **Home Dashboard (`/`):** Total distance, training sessions, total/average time, average speed (km/h), average pace (min/km), best performance (fastest pace), month-over-month distance growth, and latest session card.
- **Record Management:** Add, view, edit, delete, search by exact date, filter by sport or date range, paginate records, and export filtered/all records to CSV. Enforces one session per date with automatic speed and pace calculation.
- **Historical Analysis (`/analysis`):** Daily, monthly, and yearly Pandas & NumPy breakdowns (including growth percentages and best-performing year).
- **7 Dynamic Matplotlib Charts:** Distance over time, Time over time, Average pace over time, Daily performance, Monthly comparison, Yearly comparison, and Historical progress vs. Future prediction—all automatically refreshed when records or theme settings change.
- **Future Performance Estimates:** Statistical forecasting (NumPy linear regression blended with recent moving average and realistic bounds) for next month, next 3 months, future pace, and expected growth. Displays clear warnings when insufficient data is available.
- **Mode Preferences (`/mode`):** Persistent Light/Dark theme (including chart colors), time format (`HH:MM:SS` vs. concise), decimal precision, table rows per page, and chart gridline toggle.
- **About & Connect (`/about`, `/connect`):** Project overview and configurable contact links managed cleanly in `config.py`.

---

## Windows 11 Installation & Running Guide (VS Code)

1. **Extract the ZIP file** and open the `sports_tracker` folder in **VS Code**.
2. Open the PowerShell terminal in VS Code (**Ctrl + `**).
3. Run these commands one by one:

```powershell
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
.env\Scripts\Activate.ps1

# Install required Python packages
pip install -r requirements.txt

# Start the Flask web server
python app.py
```

> **Note:** If PowerShell blocks `Activate.ps1`, run this command once and then activate again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

4. Open your browser and visit:
   **http://127.0.0.1:5000**

---

## Configuring Contact Links

Open `config.py`, edit the `CONNECT_LINKS` list with your real URLs and handles, change `"configured": False` to `"configured": True`, and restart Flask.

---

## Project Structure

```text
sports_tracker/
├── app.py                  # Flask routes, validation, CSV export
├── config.py               # App constants & configurable Connect links
├── database.py             # SQLite initialization, CRUD & persistent settings
├── calculations.py         # Speed/pace math, validation & formatters
├── analysis.py             # Pandas & NumPy daily/monthly/yearly analytics
├── graphs.py               # Matplotlib generation for all 7 charts
├── prediction.py           # Statistical forecasting & minimum-data guardrails
├── requirements.txt        # Python dependencies
├── README.md               # Setup & usage documentation
├── database/
│   └── sports.db           # Auto-created persistent SQLite database
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── edit.html
│   ├── analysis.html
│   ├── mode.html
│   ├── about.html
│   └── connect.html
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── main.js
    └── graphs/             # Auto-generated PNG charts
```
