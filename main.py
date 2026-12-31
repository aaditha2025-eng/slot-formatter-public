import sys
from pathlib import Path
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table

from config import load_config
from state import RunningList
from models import Row
import cleaning
import interactive
import importers
import export

console = Console()
config = load_config()
state = RunningList()

def map_dict_to_row(raw_dict: dict, global_date=None) -> list[Row]:
    """
    Takes a raw dictionary, applies cleaning, triggers interactive prompts,
    and returns a list of Row objects (list because of multi-slot explosion).
    """
    # 1. Map columns if standard headers aren't used but we can guess them
    # For now, assume standard headers or attempt loose match
    reg = str(raw_dict.get("Registration Number", raw_dict.get("Timestamp", ""))) 
    if "Registration Number" in raw_dict: reg = raw_dict["Registration Number"]
    
    name = str(raw_dict.get("Student Name", raw_dict.get("Name", "")))
    date_str = str(raw_dict.get("Date", ""))
    time_str = str(raw_dict.get("Time", raw_dict.get("Slots", "")))
    
    # Check for column swap
    if reg and name:
        if not cleaning.is_valid_reg_number(cleaning.clean_reg_number(reg)) and cleaning.is_valid_reg_number(cleaning.clean_reg_number(name)):
            if interactive.confirm_column_swap(reg, name):
                reg, name = name, reg

    # Clean
    reg_clean = cleaning.clean_reg_number(reg)
    if not cleaning.is_valid_reg_number(reg_clean) and reg_clean:
        # Here we could check for O/0 typos, but for now we just flag it
        console.print(f"[red]Warning[/red]: Reg number {reg_clean} does not match pattern.")
        # Try to fix O/0
        fixed = reg_clean.replace("O", "0").replace("I", "1")
        if fixed != reg_clean and cleaning.is_valid_reg_number(fixed):
            if interactive.confirm_reg_correction(reg_clean, fixed):
                reg_clean = fixed

    name_clean = cleaning.clean_name(name)
    
    # Date
    d = cleaning.parse_date_robust(date_str, default_date=global_date)
    if not d and global_date:
        d = global_date
    if not d:
        date_str = interactive.ask_missing_date(raw_dict)
        if date_str.lower() == 'skip':
            return []
        d = cleaning.parse_date_robust(date_str)

    # Time (Handle multi-slot explosion)
    # E.g. "8:00 AM - 9:40 AM, 2:00 PM - 3:40 PM"
    raw_times = [t.strip() for t in time_str.split(",") if t.strip()]
    if not raw_times:
        raw_times = [time_str]
        
    rows = []
    for rt in raw_times:
        matches = cleaning.fuzzy_match_slot(rt, config)
        if len(matches) == 1:
            canonical = matches[0]
            rows.append(Row(reg_clean, name_clean, d, canonical))
        elif len(matches) > 1:
            action = interactive.resolve_multi_window_span(rt, matches)
            if action == "a": # Split
                for m in matches:
                    rows.append(Row(reg_clean, name_clean, d, m))
            elif action == "b": # Custom
                rows.append(Row(reg_clean, name_clean, d, cleaning.normalize_time_separator(rt)))
            elif action == "c": # Snap
                rows.append(Row(reg_clean, name_clean, d, matches[0]))
        else:
            # No match
            console.print(f"[red]Unrecognized time slot[/red]: {rt}")
            ans = Prompt.ask("Enter canonical slot manually, or 'skip'")
            if ans.lower() != 'skip':
                rows.append(Row(reg_clean, name_clean, d, ans))
                
    return rows

def process_and_add(raw_dicts, global_date=None):
    added_count = 0
    for i, rd in enumerate(raw_dicts):
        console.print(f"Processing row {i+1}...")
        new_rows = map_dict_to_row(rd, global_date)
        for nr in new_rows:
            if not nr.reg_number and not nr.name:
                continue # Unrecoverable
                
            exact, near, genuine = state.find_conflicts(nr, config["near_duplicate_tolerance_minutes"])
            if exact:
                console.print(f"Skipping exact duplicate: {nr.name}")
                continue
            if near:
                choice = interactive.resolve_near_duplicate(nr, near)
                if choice == "1":
                    pass # Keep existing
                elif choice == "2":
                    state.remove(near)
                    state.add(nr)
                    added_count += 1
                elif choice == "3":
                    # Snap both. For simplicity here we just add new and remove old, assuming it's canonical
                    state.remove(near)
                    state.add(nr)
                    added_count += 1
                continue
            if genuine:
                choice = interactive.resolve_genuine_conflict(nr, genuine)
                if choice == "0":
                    for c in genuine: state.remove(c)
                    state.add(nr)
                    added_count += 1
                elif choice == "skip":
                    pass
                else:
                    pass # user kept existing
                continue
                
            state.add(nr)
            added_count += 1
    
    console.print(f"[green]Successfully added {added_count} rows.[/green]")

def show_running_list():
    table = Table(title="Running List")
    table.add_column("Reg No")
    table.add_column("Name")
    table.add_column("Date")
    table.add_column("Time")
    
    for r in state.rows:
        table.add_row(r.reg_number, r.name, str(r.date), r.time_str)
        
    console.print(table)

def main():
    while True:
        console.print("\n[bold cyan]OD / Audition Slot-Sheet Formatter[/bold cyan]")
        console.print("1. Load CSV/Excel File")
        console.print("2. Paste structured text (tab-separated)")
        console.print("3. Paste free-text messages")
        console.print("4. View Running List")
        console.print("5. Export to Excel/TSV")
        console.print("6. Exit")
        
        choice = Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5", "6"])
        
        if choice == "1":
            filepath = Prompt.ask("Enter file path").strip('"\'')
            try:
                dicts = importers.load_file_to_dicts(Path(filepath))
                process_and_add(dicts)
            except Exception as e:
                console.print(f"[red]Error loading file: {e}[/red]")
                
        elif choice == "2":
            console.print("Paste tabular data below. Enter a blank line to finish:")
            lines = []
            while True:
                line = input()
                if not line: break
                lines.append(line)
            if lines:
                dicts = importers.parse_pasted_tabular("\n".join(lines))
                process_and_add(dicts)
                
        elif choice == "3":
            console.print("Paste free-text messages. Enter a blank line to finish:")
            lines = []
            while True:
                line = input()
                if not line: break
                lines.append(line)
            if lines:
                global_date_str = Prompt.ask("Enter a default date for relative phrases (e.g. today/tomorrow), or leave blank", default="")
                gd = cleaning.parse_date_robust(global_date_str) if global_date_str else None
                dicts = importers.parse_free_text_requests("\n".join(lines), gd)
                
                # Show interpreted preview
                console.print("[yellow]Interpreted candidate rows:[/yellow]")
                for d in dicts: console.print(d)
                
                if Prompt.ask("Proceed?", choices=["y", "n"]) == "y":
                    process_and_add(dicts, gd)
                    
        elif choice == "4":
            show_running_list()
            
        elif choice == "5":
            out_path = Prompt.ask("Output file name", default="output.xlsx")
            mode = Prompt.ask("Export mode", choices=["single", "per-slot"], default="single")
            fmt = Prompt.ask("Date format", default=config["default_date_format"])
            if out_path.endswith('.xlsx'):
                export.export_to_excel(state, out_path, mode, fmt)
            elif out_path.endswith('.tsv') or out_path.endswith('.txt'):
                export.export_to_tsv(state, out_path, fmt)
            else:
                console.print("[red]Unknown extension. Please use .xlsx or .tsv[/red]")
                continue
            console.print(f"[green]Exported to {out_path}[/green]")
            
        elif choice == "6":
            break

if __name__ == "__main__":
    main()
