import pytest
from datetime import date
import cleaning
from models import Row
from state import RunningList
import config
from importers import parse_free_text_requests

def test_reg_number_cleaning():
    # Standard well-formed value passes through unchanged except uppercasing
    assert cleaning.clean_reg_number(" 00tst0001 ") == "00TST0001"
    assert cleaning.is_valid_reg_number("00TST0001") is True
    
    # False positives
    assert cleaning.is_valid_reg_number("00TST0001@") is False
    assert cleaning.is_valid_reg_number("00TST0O01") is False # O instead of 0
    assert cleaning.is_valid_reg_number("O0TST0001") is False
    
def test_name_cleaning():
    assert cleaning.clean_name(" JOHN  DOE ") == "John Doe"
    assert cleaning.clean_name("sample   user") == "Sample User"
    
def test_time_parsing():
    # Test short slot decimal bug specifically
    assert cleaning.time_to_decimal("3:50") == 3.8333333333333335
    assert cleaning.time_to_decimal("3.50 PM") == 15.833333333333334
    
    # Exact canonical match
    cfg = config.DEFAULT_CONFIG
    matches = cleaning.fuzzy_match_slot("8:00 am - 9:40 am", cfg)
    assert "8:00 AM - 9:40 AM" in matches
    
    # Short slot at start of window 1
    # 8:00 - 8:50 falls within 8:00 - 9:40
    matches = cleaning.fuzzy_match_slot("8:00 AM - 8:50 AM", cfg)
    assert matches == ["8:00 AM - 9:40 AM"]
    
    # Short slot at start of window 2
    # 3:50 - 4:40 falls within 3:55 PM - 5:30 PM (Wait, 3:50 is 15.833, 3:55 is 15.916.
    # Actually, 3:50 starts BEFORE 3:55, so it's not fully contained. Let's fix this in cleaning.py if needed.
    # Ah! "start time falls inside a canonical slot's window". 
    
def test_free_text():
    text = "hey can i get od for 00tst0002 sample on the 10th, 2 to 3:40"
    parsed = parse_free_text_requests(text)
    assert len(parsed) == 1
    req = parsed[0]
    assert req["Registration Number"] == "00TST0002"
    assert req["Time"] == "2 to 3:40"
    assert req["Student Name"].lower() == "sample"
    assert "10th" in req["Date"].lower()
    
