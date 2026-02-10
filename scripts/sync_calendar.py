#!/usr/bin/env python3
"""
Sync hackathons to Google Calendar via gog CLI.
Creates 3 events per hackathon: Registration Opens, Work Period, Submission Deadline.
"""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

def load_hackathons():
    """Load hackathons from JSON file."""
    # Look for hackathons.json in workspace root
    workspace = Path(__file__).parent.parent.parent.parent
    hackathons_file = workspace / "hackathons.json"
    
    if not hackathons_file.exists():
        print(f"Error: {hackathons_file} not found", file=sys.stderr)
        sys.exit(1)
    
    with open(hackathons_file, encoding='utf-8') as f:
        return json.load(f)

def format_datetime_pst(dt_str):
    """Convert ISO datetime to PST RFC3339 format for gog CLI."""
    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    # Format with PST offset
    return dt.strftime('%Y-%m-%dT%H:%M:%S-08:00')

def format_date(date_str):
    """Format date for all-day events (YYYY-MM-DD)."""
    if 'T' in date_str:
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d')
    return date_str

def create_calendar_event(title, start, end=None, all_day=False):
    """Create a Google Calendar event using gog CLI."""
    cmd = ['gog', 'calendar', 'add']
    
    if all_day:
        # All-day event: use --from with date only
        cmd.extend(['--from', format_date(start)])
        if end:
            cmd.extend(['--to', format_date(end)])
    else:
        # Timed event: use --from and --to with full RFC3339 timestamps
        cmd.extend(['--from', format_datetime_pst(start)])
        if end:
            cmd.extend(['--to', format_datetime_pst(end)])
    
    cmd.append(title)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✓ Created: {title}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed: {title}", file=sys.stderr)
        print(f"  Error: {e.stderr}", file=sys.stderr)
        return False

def sync_hackathon(hackathon):
    """Create 3 calendar events for a hackathon."""
    name = hackathon.get('name', 'Unknown Hackathon')
    reg_start = hackathon.get('registration_start')
    work_start = hackathon.get('work_start')
    deadline = hackathon.get('deadline')
    
    print(f"\n{name}:")
    
    events_created = 0
    
    # 1. Registration Opens (timed event)
    if reg_start:
        if create_calendar_event(
            f"[R] {name} - Registration Opens",
            reg_start,
            all_day=False
        ):
            events_created += 1
    
    # 2. Work Period Starts (all-day event from work_start to deadline)
    if work_start and deadline:
        if create_calendar_event(
            f"[W] {name} - Work Period",
            work_start,
            deadline,
            all_day=True
        ):
            events_created += 1
    
    # 3. Submission Deadline (timed event)
    if deadline:
        if create_calendar_event(
            f"[D] {name} - Submission Deadline",
            deadline,
            all_day=False
        ):
            events_created += 1
    
    return events_created

def main():
    """Sync all hackathons to Google Calendar."""
    data = load_hackathons()
    hackathons = data.get('hackathons', [])
    
    if not hackathons:
        print("No hackathons found in hackathons.json")
        return
    
    print(f"Syncing {len(hackathons)} hackathons to Google Calendar...")
    
    total_created = 0
    for hackathon in hackathons:
        total_created += sync_hackathon(hackathon)
    
    print(f"\n✓ Created {total_created} calendar events")

if __name__ == '__main__':
    main()
