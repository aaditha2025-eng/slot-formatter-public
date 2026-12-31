from rich.console import Console
from rich.prompt import Prompt, Confirm
from models import Row

console = Console()

def ask_missing_date(row_data) -> str:
    console.print(f"[bold red]Missing Date[/bold red] for row: {row_data}")
    return Prompt.ask("Please enter the date (e.g., 2026-09-10) or type 'skip' to ignore this row")

def confirm_reg_correction(raw: str, corrected: str) -> bool:
    console.print(f"Possible typo in Registration Number: [yellow]{raw}[/yellow].")
    return Confirm.ask(f"Correct to [green]{corrected}[/green]?", default=True)

def resolve_multi_window_span(raw: str, overlapped: list) -> str:
    console.print(f"[bold red]Time spans multiple slots[/bold red]: [yellow]{raw}[/yellow]")
    console.print("It overlaps with:")
    for i, slot in enumerate(overlapped):
        console.print(f"  {i+1}. {slot}")
    
    options = ["Split into multiple rows", "Keep as custom range", "Snap to nearest single slot"]
    for i, opt in enumerate(options):
        console.print(f"  {chr(97+i)}. {opt}")
        
    choice = Prompt.ask("Choose action", choices=["a", "b", "c"], default="a")
    return choice

def resolve_near_duplicate(new_row: Row, existing_row: Row) -> str:
    console.print(f"[bold yellow]Near-duplicate found[/bold yellow] for {new_row.name} on {new_row.date}")
    console.print(f"  Existing: {existing_row.time_str}")
    console.print(f"  New:      {new_row.time_str}")
    
    choice = Prompt.ask("Which one to keep? (1=Existing, 2=New, 3=Snap both to nearest canonical)", choices=["1", "2", "3"])
    return choice

def resolve_genuine_conflict(new_row: Row, conflicting_rows: list[Row]) -> str:
    console.print(f"[bold red]Genuine conflict found[/bold red] for {new_row.name} on {new_row.date}")
    console.print(f"  New: {new_row.time_str}")
    console.print("  Existing:")
    for i, cr in enumerate(conflicting_rows):
        console.print(f"    {i+1}. {cr.time_str}")
        
    choice = Prompt.ask("Which one is correct? (0=New, 1=Existing 1, etc., or 'skip' to ignore new)", default="skip")
    return choice

def confirm_column_swap(val1: str, val2: str) -> bool:
    console.print(f"[bold yellow]Possible column swap detected.[/bold yellow]")
    console.print(f"  Col 1 (Reg?): {val1}")
    console.print(f"  Col 2 (Name?): {val2}")
    return Confirm.ask("Swap them back?", default=True)
