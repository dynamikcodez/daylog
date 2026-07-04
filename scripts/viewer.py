#!/usr/bin/env python3
"""
DayLog Viewer — Terminal-based session browser
Browse screenshots by day, open images, add notes.
"""

import os
import sys
import json
import subprocess
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

DAYLOG_DIR = Path.home() / "daylog"
SCREENSHOTS_DIR = DAYLOG_DIR / "screenshots"
NOTES_FILE = DAYLOG_DIR / "notes.json"
LOG_FILE = DAYLOG_DIR / "daylog.log"

# ── Colors ────────────────────────────────────────────────────
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    CYAN   = "\033[36m"
    GREEN  = "\033[32m"
    YELLOW = "\033[33m"
    RED    = "\033[31m"
    WHITE  = "\033[97m"
    GRAY   = "\033[90m"
    BG_DARK = "\033[48;5;234m"

def bold(s): return f"{C.BOLD}{s}{C.RESET}"
def dim(s):  return f"{C.DIM}{C.GRAY}{s}{C.RESET}"
def cyan(s): return f"{C.CYAN}{s}{C.RESET}"
def green(s): return f"{C.GREEN}{s}{C.RESET}"
def yellow(s): return f"{C.YELLOW}{s}{C.RESET}"
def red(s): return f"{C.RED}{s}{C.RESET}"

# ── Notes persistence ─────────────────────────────────────────
def load_notes():
    if NOTES_FILE.exists():
        with open(NOTES_FILE) as f:
            return json.load(f)
    return {}

def save_notes(notes):
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f, indent=2)

# ── File utils ────────────────────────────────────────────────
def get_days():
    """Return sorted list of days that have screenshots."""
    if not SCREENSHOTS_DIR.exists():
        return []
    days = [d for d in SCREENSHOTS_DIR.iterdir() if d.is_dir()]
    return sorted(days, reverse=True)

def get_screenshots(day_dir: Path):
    """Return sorted list of screenshots in a day directory."""
    shots = list(day_dir.glob("*.png")) + list(day_dir.glob("*.jpg"))
    return sorted(shots)

def parse_time_from_filename(path: Path):
    """Extract HH:MM from filename like 2025-07-04_14-30-00.png"""
    try:
        parts = path.stem.split("_")
        if len(parts) >= 2:
            t = parts[1].replace("-", ":")
            return t[:5]  # HH:MM
    except Exception:
        pass
    return "??"

def open_image(path: Path):
    """Open image in default viewer."""
    openers = ["eog", "feh", "display", "xdg-open", "shotwell", "gthumb"]
    for opener in openers:
        if subprocess.run(["which", opener], capture_output=True).returncode == 0:
            subprocess.Popen([opener, str(path)], 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            return True
    print(red(f"No image viewer found. Install one: sudo apt install feh"))
    return False

def file_size_kb(path: Path):
    try:
        return path.stat().st_size // 1024
    except Exception:
        return 0

# ── Stats ─────────────────────────────────────────────────────
def day_stats(day_dir: Path):
    shots = get_screenshots(day_dir)
    if not shots:
        return {"count": 0, "span": "--", "size_mb": 0}
    
    first = parse_time_from_filename(shots[0])
    last  = parse_time_from_filename(shots[-1])
    total_kb = sum(file_size_kb(s) for s in shots)
    
    return {
        "count": len(shots),
        "span": f"{first} → {last}",
        "size_mb": round(total_kb / 1024, 1)
    }

# ── Views ─────────────────────────────────────────────────────
def clear():
    os.system("clear")

def header(title="DayLog"):
    width = 60
    print(f"\n{C.CYAN}{'─' * width}{C.RESET}")
    print(f"{C.BOLD}{C.WHITE}  {title}{C.RESET}")
    print(f"{C.CYAN}{'─' * width}{C.RESET}\n")

def view_days():
    """Show all days with screenshot counts."""
    clear()
    header("DayLog — Session History")
    
    days = get_days()
    if not days:
        print(yellow("  No screenshots found yet."))
        print(dim(f"  Expected location: {SCREENSHOTS_DIR}"))
        print(dim(f"  Run: bash ~/daylog/scripts/screenshot_daemon.sh"))
        input(dim("\n  Press Enter to exit..."))
        return
    
    notes = load_notes()
    
    print(f"  {bold('Days with activity:')}\n")
    
    for i, day_dir in enumerate(days, 1):
        stats = day_stats(day_dir)
        day_notes = notes.get(day_dir.name, {})
        label = day_notes.get("_label", "")
        
        # Highlight today
        is_today = day_dir.name == datetime.now().strftime("%Y-%m-%d")
        day_str = cyan(day_dir.name) if is_today else bold(day_dir.name)
        today_tag = f" {green('[today]')}" if is_today else ""
        
        print(f"  {dim(str(i).rjust(2))}  {day_str}{today_tag}")
        print(f"       {dim(f'{stats[\"count\"]} shots  •  {stats[\"span\"]}  •  {stats[\"size_mb\"]} MB')}")
        if label:
            print(f"       {yellow('›')} {label}")
        print()
    
    print(f"  {dim('─' * 40)}")
    print(f"  {dim('[number]')} open day   {dim('[q]')} quit   {dim('[s]')} stats\n")
    
    choice = input("  → ").strip().lower()
    
    if choice == "q":
        return
    elif choice == "s":
        view_stats()
    elif choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(days):
            view_day(days[idx])
        else:
            print(red("  Invalid number."))
    
    view_days()

def view_day(day_dir: Path):
    """Show all screenshots for a specific day."""
    clear()
    
    shots = get_screenshots(day_dir)
    notes = load_notes()
    day_notes = notes.get(day_dir.name, {})
    
    is_today = day_dir.name == datetime.now().strftime("%Y-%m-%d")
    title = f"{day_dir.name}" + (" (today)" if is_today else "")
    header(f"DayLog — {title}")
    
    if not shots:
        print(yellow("  No screenshots for this day."))
        input(dim("\n  Press Enter to go back..."))
        return
    
    # Group by hour
    by_hour = defaultdict(list)
    for shot in shots:
        time_str = parse_time_from_filename(shot)
        hour = time_str[:2] if time_str != "??" else "??"
        by_hour[hour].append(shot)
    
    print(f"  {bold(str(len(shots)))} screenshots captured\n")
    
    all_indexed = []
    for hour in sorted(by_hour.keys()):
        hour_shots = by_hour[hour]
        hour_label = f"{hour}:00" if hour != "??" else "Unknown time"
        print(f"  {cyan(hour_label)}")
        
        for shot in hour_shots:
            idx = len(all_indexed) + 1
            all_indexed.append(shot)
            time_str = parse_time_from_filename(shot)
            shot_key = shot.stem
            note = day_notes.get(shot_key, "")
            size = file_size_kb(shot)
            
            note_str = f"  {yellow('›')} {note}" if note else ""
            print(f"    {dim(str(idx).rjust(3))}  {time_str}  {dim(f'{size}KB')}{note_str}")
        print()
    
    # Day label
    day_label = day_notes.get("_label", "")
    if day_label:
        print(f"  {yellow('Day label:')} {day_label}\n")
    
    print(f"  {dim('─' * 40)}")
    print(f"  {dim('[number]')} open screenshot   {dim('[n NUM]')} add note")
    print(f"  {dim('[l]')} set day label   {dim('[e]')} export summary   {dim('[b]')} back\n")
    
    choice = input("  → ").strip()
    
    if choice == "b" or choice == "":
        return
    elif choice == "l":
        label = input(f"  Day label (current: {day_label or 'none'}): ").strip()
        if label:
            if day_dir.name not in notes:
                notes[day_dir.name] = {}
            notes[day_dir.name]["_label"] = label
            save_notes(notes)
            print(green("  ✓ Label saved"))
        view_day(day_dir)
    elif choice == "e":
        export_day_summary(day_dir, shots, notes)
        view_day(day_dir)
    elif choice.startswith("n "):
        # Add note: "n 3 Working on StoreSmith wallet"
        parts = choice.split(" ", 2)
        if len(parts) >= 2 and parts[1].isdigit():
            idx = int(parts[1]) - 1
            if 0 <= idx < len(all_indexed):
                shot = all_indexed[idx]
                note_text = parts[2] if len(parts) > 2 else input("  Note: ").strip()
                if note_text:
                    if day_dir.name not in notes:
                        notes[day_dir.name] = {}
                    notes[day_dir.name][shot.stem] = note_text
                    save_notes(notes)
                    print(green("  ✓ Note saved"))
        view_day(day_dir)
    elif choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(all_indexed):
            open_image(all_indexed[idx])
            view_day(day_dir)
        else:
            print(red("  Invalid number."))
            view_day(day_dir)
    else:
        view_day(day_dir)

def export_day_summary(day_dir: Path, shots, notes):
    """Export a markdown summary of the day."""
    day_notes = notes.get(day_dir.name, {})
    day_label = day_notes.get("_label", "")
    
    lines = [
        f"# DayLog — {day_dir.name}",
        f"",
    ]
    if day_label:
        lines.append(f"**{day_label}**\n")
    
    lines += [
        f"**{len(shots)} screenshots captured**\n",
        f"## Timeline\n",
    ]
    
    for shot in shots:
        time_str = parse_time_from_filename(shot)
        note = day_notes.get(shot.stem, "")
        note_str = f" — {note}" if note else ""
        lines.append(f"- `{time_str}` {shot.name}{note_str}")
    
    out_path = DAYLOG_DIR / f"summary_{day_dir.name}.md"
    out_path.write_text("\n".join(lines))
    print(green(f"\n  ✓ Summary exported: {out_path}"))

def view_stats():
    """Overall stats across all days."""
    clear()
    header("DayLog — Stats")
    
    days = get_days()
    if not days:
        print(yellow("  No data yet."))
        input(dim("\n  Press Enter..."))
        return
    
    total_shots = 0
    total_size_mb = 0
    
    for day_dir in days:
        stats = day_stats(day_dir)
        total_shots += stats["count"]
        total_size_mb += stats["size_mb"]
    
    print(f"  {bold('Total days tracked:')}  {cyan(str(len(days)))}")
    print(f"  {bold('Total screenshots:')}  {cyan(str(total_shots))}")
    print(f"  {bold('Total storage:')}      {cyan(f'{total_size_mb:.1f} MB')}\n")
    
    if days:
        print(f"  {bold('Most active day:')}")
        most_active = max(days, key=lambda d: day_stats(d)["count"])
        stats = day_stats(most_active)
        print(f"    {cyan(most_active.name)} — {stats['count']} shots\n")
    
    print(dim("  ─" * 20))
    input(dim("\n  Press Enter to go back..."))

# ── Entry point ───────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="DayLog viewer")
    parser.add_argument("--day", help="Jump to specific day (YYYY-MM-DD)")
    parser.add_argument("--stats", action="store_true", help="Show stats")
    args = parser.parse_args()
    
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    
    if args.stats:
        view_stats()
    elif args.day:
        day_dir = SCREENSHOTS_DIR / args.day
        if day_dir.exists():
            view_day(day_dir)
        else:
            print(red(f"No screenshots found for {args.day}"))
    else:
        try:
            view_days()
        except KeyboardInterrupt:
            print(f"\n{dim('  Exited.')}\n")

if __name__ == "__main__":
    main()
