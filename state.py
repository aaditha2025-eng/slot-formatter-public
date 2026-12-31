import csv
from pathlib import Path
from datetime import date
from models import Row

STATE_FILE = Path("running_list.csv")

class RunningList:
    def __init__(self):
        self.rows = []
        self.load()
        
    def load(self):
        if not STATE_FILE.exists():
            return
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                d = None
                if r["Date"]:
                    d = date.fromisoformat(r["Date"])
                self.rows.append(Row(
                    reg_number=r["Registration Number"],
                    name=r["Student Name"],
                    date=d,
                    time_str=r["Time"]
                ))
                
    def save(self):
        with open(STATE_FILE, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["Registration Number", "Student Name", "Date", "Time"])
            writer.writeheader()
            for r in self.rows:
                writer.writerow(r.to_dict())
                
    def add(self, row: Row):
        self.rows.append(row)
        self.save()
        
    def remove(self, row: Row):
        if row in self.rows:
            self.rows.remove(row)
            self.save()

    def find_conflicts(self, row: Row, tolerance_minutes=10):
        """
        Returns a tuple of (exact_duplicate, near_duplicate, genuine_conflict)
        exact_duplicate: Row | None
        near_duplicate: Row | None
        genuine_conflict: list[Row]
        """
        from cleaning import parse_time_range
        
        conflicts = []
        for r in self.rows:
            if r.reg_number == row.reg_number and r.date == row.date:
                conflicts.append(r)
                
        if not conflicts:
            return None, None, []
            
        exact = None
        near = None
        genuine = []
        
        row_range = parse_time_range(row.time_str)
        
        for c in conflicts:
            if c.time_str == row.time_str:
                exact = c
                continue
                
            c_range = parse_time_range(c.time_str)
            if row_range and c_range:
                start_diff = abs(row_range[0] - c_range[0]) * 60
                end_diff = abs(row_range[1] - c_range[1]) * 60
                
                # If they overlap or are very close
                if start_diff <= tolerance_minutes and end_diff <= tolerance_minutes:
                    near = c
                    continue
                    
            # If not exact and not near, it's a genuine conflict
            # Wait, it might be a valid multi-slot registration!
            # If they don't overlap at all, it's a multi-slot, NOT a conflict.
            if row_range and c_range:
                # Overlap condition
                if max(row_range[0], c_range[0]) < min(row_range[1], c_range[1]):
                    genuine.append(c)
                else:
                    # Non-overlapping -> Multi-slot registration, valid!
                    pass
            else:
                # If we couldn't parse ranges, assume conflict to be safe
                genuine.append(c)
                
        return exact, near, genuine

