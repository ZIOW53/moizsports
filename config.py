import os

APP_NAME = "MOIZSPORTS"
APP_TAGLINE = "Personal Sports Performance Tracker & Analytics Dashboard"
DEVELOPER_NAME = "Moiz"

SECRET_KEY = os.environ.get(
    "MOIZSPORTS_SECRET_KEY",
    "moizsports-local-dev-secret-key-2026",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
DATABASE_PATH = os.path.join(DATABASE_DIR, "sports.db")
GRAPHS_DIR = os.path.join(BASE_DIR, "static", "graphs")

ALLOWED_SPORTS = ("Running", "Swimming")

DEFAULT_SETTINGS = {
    "theme": "light",
    "time_format": "hms",
    "decimal_precision": 2,
    "rows_per_page": 10,
    "show_gridlines": 1,
}

# Update these placeholders with your real links whenever you are ready.
# Set "configured": True once you replace a placeholder URL.
CONNECT_LINKS = [
    {
        "platform": "GitHub",
        "label": "View Projects & Source Code",
        "url": "https://github.com/ZIOW53/ZIOW53",
        "handle": "@ZIOW53",
        "configured": True,
    },
    {
        "platform": "LinkedIn",
        "label": "Professional Profile",
        "url": "https://www.linkedin.com/in/moiz-saiyed-ziow/",
        "handle": "linkedin.com/in/moiz-saiyed-ziow",
        "configured": True,
    },
    {
        "platform": "Email",
        "label": "Direct Email Contact",
        "url": "mailto:moiz.saiyed@example.com",
        "handle": "moiz.saiyed@example.com",
        "configured": True,
    },
    {
        "platform": "Portfolio / Website",
        "label": "Personal Website",
        "url": "http://127.0.0.1:5000/connect",
        "handle": "your-website.example.com",
        "configured": True,
    },
]
