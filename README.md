# OD / Audition Slot-Sheet Formatter

An interactive Python CLI tool for cleaning, validating, and standardising On-Duty (OD) and audition slot spreadsheets and messages.

## Features
- Import rows from CSV/Excel files, pasted tab-separated text, or unstructured free-text messages.
- Detect swapped Registration Number / Student Name columns and prompt to fix common `O`/`0` or `I`/`1` typos.
- Match raw time ranges against configurable canonical slots in `config.json`, prompting on multi-window spans or unrecognised entries.
- Skip exact duplicates and prompt interactively on near-duplicates and overlapping conflicts.
- Export the running list to single-sheet or per-slot Excel (`.xlsx`) workbooks or TSV files.

## Setup and usage
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Run tests with:
```bash
pytest
```

## AI-Assisted Development
This project was developed with AI assistance from Google Antigravity and Codex.
