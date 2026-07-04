#!/usr/bin/env python3
"""
DayLog — Daily Summary Generator
Reads screenshot timestamps + your notes and generates a 
structured content brief: what you built, what to write about.

Usage:
    python3 summarize_day.py              # summarize today
    python3 summarize_day.py --day 2025-07-04
    python3 summarize_day.py --week       # summarize last 7 days
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

DAYLOG_DIR = Path.home() / "daylog"
SCREENSHOTS_DIR = DAYLOG_DIR / "screenshots"
NOTES_FILE = DAYLOG_DIR / "notes.json"

def load_notes():
    if NOTES_FILE.exists():
        with open(NOTES_FILE) as f:
            return json.load(f)
    return {}

def parse_time_from_filename(path: Path):
    try:
        parts = path.stem.split("_")
        if len(parts) >= 2:
            t = parts[1].replace("-", ":")
            return t[:5]
    except Exception:
        pass
    return "??"

def build_day_context(day: str, notes: dict) -> dict:
    """Build context dict for a specific day."""
    day_dir = SCREENSHOTS_DIR / day
    if not day_dir.exists():
        return None
    
    shots = sorted(list(day_dir.glob("*.png")) + list(day_dir.glob("*.jpg")))
    if not shots:
        return None
    
    day_notes = notes.get(day, {})
    label = day_notes.get("_label", "")
    
    # Timeline
    timeline = []
    for shot in shots:
        time_str = parse_time_from_filename(shot)
        note = day_notes.get(shot.stem, "")
        timeline.append({"time": time_str, "note": note})
    
    # Activity hours
    by_hour = defaultdict(int)
    for t in timeline:
        h = t["time"][:2] if t["time"] != "??" else "??"
        by_hour[h] += 1
    
    # Active window (first to last shot)
    first = timeline[0]["time"] if timeline else "--"
    last  = timeline[-1]["time"] if timeline else "--"
    
    # Annotated notes only
    annotated = [(t["time"], t["note"]) for t in timeline if t["note"]]
    
    return {
        "day": day,
        "label": label,
        "shot_count": len(shots),
        "active_window": f"{first} → {last}",
        "annotated_moments": annotated,
        "peak_hour": max(by_hour, key=by_hour.get) if by_hour else "??",
        "timeline_summary": f"{len(shots)} captures from {first} to {last}"
    }

def format_context_for_prompt(contexts: list[dict]) -> str:
    lines = []
    for ctx in contexts:
        if not ctx:
            continue
        lines.append(f"DATE: {ctx['day']}")
        if ctx['label']:
            lines.append(f"DAY LABEL: {ctx['label']}")
        lines.append(f"ACTIVITY: {ctx['timeline_summary']}")
        lines.append(f"PEAK HOUR: {ctx['peak_hour']}:00")
        if ctx['annotated_moments']:
            lines.append("ANNOTATED MOMENTS:")
            for time, note in ctx['annotated_moments']:
                lines.append(f"  {time} — {note}")
        lines.append("")
    return "\n".join(lines)

def generate_summary(contexts: list[dict]):
    """Call Claude API to generate summary. Falls back to local if no key."""
    
    context_text = format_context_for_prompt(contexts)
    
    prompt = f"""You are analyzing a builder's daily activity log based on screenshot timestamps and annotations.

ACTIVITY DATA:
{context_text}

Generate a structured daily summary with these sections:

1. WHAT I BUILT / DID TODAY
   - Bullet list of concrete activities inferred from timing patterns and notes
   - Be specific, not vague

2. PEAK FOCUS WINDOW
   - When was the builder most active?

3. CONTENT ANGLES (3-5 ideas)
   - Tweet threads, blog posts, or short-form content that could come out of this session
   - Specific, actionable titles

4. TOMORROW'S MOMENTUM
   - One thing to pick up first thing based on today's session

Keep it compressed and useful. No filler. Builder voice."""

    # Try Claude API
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    
    if api_key:
        try:
            import urllib.request
            import urllib.error
            
            payload = json.dumps({
                "model": "claude-sonnet-4-6",
                "max_tokens": 1000,
                "messages": [{"role": "user", "content": prompt}]
            }).encode()
            
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=payload,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
                return data["content"][0]["text"]
                
        except Exception as e:
            print(f"⚠ API call failed: {e}")
            print("→ Falling back to local summary\n")
    
    # Fallback: local structured summary
    lines = ["─" * 50]
    for ctx in contexts:
        if not ctx:
            continue
        lines.append(f"\n📅 {ctx['day']}")
        if ctx['label']:
            lines.append(f"   {ctx['label']}")
        lines.append(f"\n📸 {ctx['shot_count']} screenshots | {ctx['active_window']}")
        lines.append(f"⚡ Peak activity: {ctx['peak_hour']}:00")
        
        if ctx['annotated_moments']:
            lines.append("\n📝 Annotated moments:")
            for time, note in ctx['annotated_moments']:
                lines.append(f"   {time}  {note}")
        
        lines.append("")
    
    lines.append("─" * 50)
    lines.append("\n💡 Tip: Add ANTHROPIC_API_KEY to your environment for AI-powered summaries")
    lines.append("   export ANTHROPIC_API_KEY=your_key_here")
    lines.append("   (Add to ~/.bashrc for persistence)")
    
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description="DayLog summary generator")
    parser.add_argument("--day", help="Specific day (YYYY-MM-DD). Default: today")
    parser.add_argument("--week", action="store_true", help="Summarize last 7 days")
    parser.add_argument("--save", action="store_true", help="Save output to file")
    args = parser.parse_args()
    
    notes = load_notes()
    
    if args.week:
        days = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        label = "Last 7 Days"
    else:
        day = args.day or datetime.now().strftime("%Y-%m-%d")
        days = [day]
        label = day
    
    contexts = [build_day_context(d, notes) for d in days]
    contexts = [c for c in contexts if c]  # filter empty
    
    if not contexts:
        print(f"⚠ No data found for {label}")
        print(f"  Screenshots expected in: {SCREENSHOTS_DIR}")
        sys.exit(1)
    
    print(f"\n🧠 Generating summary for {label}...\n")
    
    summary = generate_summary(contexts)
    
    print(summary)
    
    if args.save:
        out_path = DAYLOG_DIR / f"summary_{label.replace(' ', '_')}.md"
        out_path.write_text(f"# DayLog Summary — {label}\n\n{summary}\n")
        print(f"\n✓ Saved: {out_path}")

if __name__ == "__main__":
    main()
