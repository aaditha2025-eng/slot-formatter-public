import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter
from pathlib import Path
from config import load_config
from state import RunningList
import csv

def _apply_formatting(ws, config, date_format):
    # Header format
    teal_fill = PatternFill(start_color=config["header_color"], end_color=config["header_color"], fill_type="solid")
    white_font = Font(color="FFFFFF", bold=True)
    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                         top=Side(style='thin'), bottom=Side(style='thin'))
                         
    # Apply header styles
    for col in range(1, 5):
        cell = ws.cell(row=1, column=col)
        cell.fill = teal_fill
        cell.font = white_font
        cell.border = thin_border
        
    # Apply data styles
    for row in range(2, ws.max_row + 1):
        for col in range(1, 5):
            cell = ws.cell(row=row, column=col)
            cell.border = thin_border
            
            # Date column formatting - strictly text
            if col == 3: # Date column
                cell.number_format = '@' # Text format
                # Ensure the value is string formatted according to date_format
                if cell.value and isinstance(cell.value, str):
                    # It's already a string from the dict
                    pass
                    
    # Adjust column widths
    ws.column_dimensions['A'].width = 22
    ws.column_dimensions['B'].width = 30
    ws.column_dimensions['C'].width = 14
    ws.column_dimensions['D'].width = 22
    
    # Freeze header
    ws.freeze_panes = "A2"
    
    # AutoFilter
    ws.auto_filter.ref = ws.dimensions

def export_to_excel(running_list: RunningList, output_path: str, mode: str = "single", date_format: str = "YYYY-MM-DD"):
    config = load_config()
    
    # Sort data: Date -> Canonical Slot Order -> Name
    canonical_slots = config["canonical_slots"]
    def slot_sort_key(time_str):
        if time_str in canonical_slots:
            return canonical_slots.index(time_str)
        return 999 # Put non-canonical at the end
        
    sorted_rows = sorted(running_list.rows, key=lambda x: (
        x.date or date.min, 
        slot_sort_key(x.time_str),
        x.name
    ))
    
    # Format dates as strings based on date_format
    def format_date(d):
        if not d: return ""
        if date_format == "YYYY-MM-DD": return d.strftime("%Y-%m-%d")
        if date_format == "DD-MM-YYYY": return d.strftime("%d-%m-%Y")
        if date_format == "YYYY/MM/DD": return d.strftime("%Y/%m/%d")
        return d.isoformat()
        
    data = [{
        "Registration Number": r.reg_number,
        "Student Name": r.name,
        "Date": format_date(r.date),
        "Time": r.time_str
    } for r in sorted_rows]
    
    wb = Workbook()
    
    if mode == "single":
        ws = wb.active
        ws.title = "All Slots"
        
        # Headers
        headers = ["Registration Number", "Student Name", "Date", "Time"]
        ws.append(headers)
        
        for d in data:
            ws.append([d["Registration Number"], d["Student Name"], d["Date"], d["Time"]])
            
        _apply_formatting(ws, config, date_format)
        
    elif mode == "per-slot":
        wb.remove(wb.active) # Remove default sheet
        
        # Group by slot
        slots = set(r.time_str for r in sorted_rows)
        for slot in sorted(slots, key=slot_sort_key):
            # Safe sheet name
            safe_title = slot.replace(":", "").replace("-", "to").replace(" ", "_")[:31]
            ws = wb.create_sheet(title=safe_title)
            
            headers = ["Registration Number", "Student Name", "Date", "Time"]
            ws.append(headers)
            
            for d in data:
                if d["Time"] == slot:
                    ws.append([d["Registration Number"], d["Student Name"], d["Date"], d["Time"]])
                    
            _apply_formatting(ws, config, date_format)
            
    wb.save(output_path)
    
def export_to_tsv(running_list: RunningList, output_path: str, date_format: str = "YYYY-MM-DD"):
    config = load_config()
    canonical_slots = config["canonical_slots"]
    def slot_sort_key(time_str):
        if time_str in canonical_slots:
            return canonical_slots.index(time_str)
        return 999
        
    sorted_rows = sorted(running_list.rows, key=lambda x: (
        x.date or date.min, 
        slot_sort_key(x.time_str),
        x.name
    ))
    
    def format_date(d):
        if not d: return ""
        if date_format == "YYYY-MM-DD": return d.strftime("%Y-%m-%d")
        if date_format == "DD-MM-YYYY": return d.strftime("%d-%m-%Y")
        if date_format == "YYYY/MM/DD": return d.strftime("%Y/%m/%d")
        return d.isoformat()
        
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["Registration Number", "Student Name", "Date", "Time"])
        for r in sorted_rows:
            writer.writerow([r.reg_number, r.name, format_date(r.date), r.time_str])
