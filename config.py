import json
import os
from pathlib import Path

CONFIG_FILE = Path("config.json")

DEFAULT_CONFIG = {
    "canonical_slots": [
        "8:00 AM - 9:40 AM",
        "09:50 AM - 11:30 AM",
        "11:40 AM - 1:30 PM",
        "8:00 AM - 1:30 PM",
        "2:00 PM - 3:40 PM",
        "3:55 PM - 5:30 PM",
        "5:30 PM - 7:30 PM",
        "2:00 PM - 7:30 PM",
        "8:00 AM - 7:30 PM"
    ],
    "default_date_format": "YYYY-MM-DD",
    "header_color": "008080", # Teal
    "near_duplicate_tolerance_minutes": 10
}

def load_config():
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
