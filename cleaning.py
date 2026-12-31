import re
from datetime import datetime, date
import dateparser
from config import load_config

def clean_reg_number(raw: str) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    # Trim and uppercase
    return raw.strip().upper()

def is_valid_reg_number(reg: str) -> bool:
    # 2-digit batch year + 2-4 letter program code + 3-4 digit number
    return bool(re.match(r"^\d{2}[A-Z]{2,4}\d{3,4}$", reg))

def clean_name(raw: str) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    # Trim, collapse multiple spaces, title case
    cleaned = re.sub(r"\s+", " ", raw.strip())
    return cleaned.title()

def parse_date_robust(raw: str, default_date: date = None) -> date:
    if not raw or not str(raw).strip():
        return None
    
    # We will use dateparser. If it's ambiguous like 08-08-2026, dateparser might just pick one.
    # The spec says we must ask if ambiguous between DD-MM and MM-DD.
    # We will handle ambiguity detection in the interactive layer by checking if day <= 12 and month <= 12 and day != month.
    
    parsed = dateparser.parse(str(raw), settings={'RELATIVE_BASE': datetime.combine(default_date or date.today(), datetime.min.time())})
    if parsed:
        return parsed.date()
    return None

def normalize_time_separator(raw: str) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    # Normalize separators: TO, to, -, –
    cleaned = re.sub(r"\s*(?i:to)\s*|\s*-\s*|\s*–\s*", " - ", str(raw))
    # Collapse multiple spaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned

def time_to_decimal(time_str: str) -> float:
    # Parses something like "9:50 AM" or "14:30" or "9.50" into a decimal float (9.833)
    # This specifically addresses the "3.50 -> 3:50" bug
    time_str = str(time_str).strip().upper()
    
    # Try to extract hours and minutes
    match = re.search(r"(\d{1,2})[:.](\d{2})\s*(AM|PM)?", time_str)
    if match:
        h = int(match.group(1))
        m = int(match.group(2))
        ampm = match.group(3)
        if ampm == "PM" and h < 12:
            h += 12
        elif ampm == "AM" and h == 12:
            h = 0
        return h + m / 60.0
    
    # Just hour
    match = re.search(r"(\d{1,2})\s*(AM|PM)?", time_str)
    if match:
        h = int(match.group(1))
        ampm = match.group(2)
        if ampm == "PM" and h < 12:
            h += 12
        elif ampm == "AM" and h == 12:
            h = 0
        return float(h)
    
    raise ValueError(f"Could not parse time: {time_str}")

def parse_time_range(raw_range: str):
    """Returns (start_decimal, end_decimal) or None"""
    normalized = normalize_time_separator(raw_range)
    parts = normalized.split(" - ")
    if len(parts) != 2:
        return None
    try:
        start = time_to_decimal(parts[0])
        end = time_to_decimal(parts[1])
        return start, end
    except ValueError:
        return None

def get_canonical_slots(config):
    slots = []
    for s in config["canonical_slots"]:
        rng = parse_time_range(s)
        if rng:
            slots.append({"str": s, "start": rng[0], "end": rng[1]})
    # Sort by start time, then end time
    return sorted(slots, key=lambda x: (x["start"], x["end"]))

def fuzzy_match_slot(raw: str, config) -> list:
    """
    Returns a list of matching canonical slot strings.
    If exact match, returns [exact].
    If short slot rounding applies, returns [rounded].
    If multi-window span, returns all overlapped windows.
    If no match, returns []
    """
    normalized = normalize_time_separator(raw)
    canonical_slots = get_canonical_slots(config)
    
    # 1. Exact match (case insensitive, space normalized)
    for cs in canonical_slots:
        # Compare normalized forms
        if normalize_time_separator(cs["str"]).upper() == normalized.upper():
            return [cs["str"]]
            
    # 2. Parse the raw range
    raw_range = parse_time_range(raw)
    if not raw_range:
        return []
    
    raw_start, raw_end = raw_range
    
    # 3. Fuzzy/short-slot rounding
    # If raw start is >= slot start and raw end <= slot end, it might fit in a slot.
    # We find the *smallest* canonical slot that fully contains the raw range.
    containing_slots = []
    for cs in canonical_slots:
        if raw_start >= cs["start"] and raw_end <= cs["end"]:
            containing_slots.append(cs)
            
    if containing_slots:
        # Sort by duration to find the tightest fit
        containing_slots.sort(key=lambda x: x["end"] - x["start"])
        return [containing_slots[0]["str"]]
        
    # 4. Multi-window span
    # The raw range covers more than one slot or parts of multiple slots.
    # e.g., 2:00 - 6:30.
    # Return all slots that overlap with the raw range, so the interactive layer can ask what to do.
    overlapped = []
    for cs in canonical_slots:
        # Overlap condition: max(start1, start2) < min(end1, end2)
        if max(raw_start, cs["start"]) < min(raw_end, cs["end"]):
            overlapped.append(cs["str"])
            
    return overlapped
