from dataclasses import dataclass
from typing import Optional
from datetime import date

@dataclass
class Row:
    reg_number: str
    name: str
    date: date
    time_str: str # The canonical time slot string
    
    def __eq__(self, other):
        if not isinstance(other, Row):
            return False
        return (self.reg_number == other.reg_number and 
                self.name == other.name and 
                self.date == other.date and 
                self.time_str == other.time_str)

    def to_dict(self):
        return {
            "Registration Number": self.reg_number,
            "Student Name": self.name,
            "Date": self.date.isoformat() if self.date else None,
            "Time": self.time_str
        }
