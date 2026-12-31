import pandas as pd
import io
import re
from pathlib import Path
from models import Row

def load_file_to_dicts(file_path: Path):
    if file_path.suffix.lower() == '.csv':
        df = pd.read_csv(file_path, dtype=str)
    elif file_path.suffix.lower() in ['.xlsx', '.xls']:
        df = pd.read_excel(file_path, dtype=str, engine='openpyxl' if file_path.suffix.lower() == '.xlsx' else None)
    else:
        raise ValueError("Unsupported file format")
        
    return df.to_dict('records')

def parse_pasted_tabular(text: str):
    """Parses tab-separated or comma-separated pasted text."""
    try:
        df = pd.read_csv(io.StringIO(text), sep='\t', dtype=str)
        if df.shape[1] == 1:
            # Fallback to comma if tab fails to split
            df = pd.read_csv(io.StringIO(text), sep=',', dtype=str)
    except Exception as e:
        return []
        
    return df.to_dict('records')

def parse_free_text_requests(text: str, default_date=None) -> list[dict]:
    """
    Extracts candidate dictionaries from raw text blocks.
    Looks for Reg No, Date, Time, and assumes the rest is Name.
    """
    requests = []
    lines = text.strip().split('\n')
    
    reg_pattern = r"\b(\d{2}[A-Za-z]{2,4}\d{3,4})\b"
    time_pattern = r"((?:\d{1,2}[:.]\d{2}|\d{1,2})\s*(?:AM|PM|am|pm)?\s*(?:-|to|TO|–)\s*(?:\d{1,2}[:.]\d{2}|\d{1,2})\s*(?:AM|PM|am|pm)?)"
    # Basic relative date matching
    date_phrases = ["today", "tomorrow", "the 10th", "sept 11th"] # Simplistic fallback
    
    for line in lines:
        if not line.strip(): continue
        
        req = {}
        
        # 1. Reg Number
        reg_match = re.search(reg_pattern, line, re.IGNORECASE)
        if reg_match:
            req["Registration Number"] = reg_match.group(1).upper()
            line = line[:reg_match.start()] + " " + line[reg_match.end():]
            
        # 2. Time
        time_match = re.search(time_pattern, line, re.IGNORECASE)
        if time_match:
            req["Time"] = time_match.group(1)
            line = line[:time_match.start()] + " " + line[time_match.end():]
            
        # 3. Date
        # In a real NLP approach we'd use dateparser.search.
        import dateparser.search
        date_matches = dateparser.search.search_dates(line, settings={'RELATIVE_BASE': default_date} if default_date else None)
        if date_matches:
            # Pick the first one
            req["Date"] = date_matches[0][0] # The string matched
            line = line.replace(date_matches[0][0], " ")
            
        # 4. Name is what's left
        # Strip out common noise words
        noise = r"\b(hey|can|i|get|od|for|on|request|half|day|full)\b"
        cleaned_name = re.sub(noise, "", line, flags=re.IGNORECASE)
        cleaned_name = re.sub(r"[^\w\s]", "", cleaned_name) # Remove punctuation
        req["Student Name"] = cleaned_name.strip()
        
        requests.append(req)
        
    return requests
