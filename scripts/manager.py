#!/usr/bin/env python3
"""
Hackathon Manager - Track hackathons, deadlines, and submission checklists
"""

import json
import sys
import io
import calendar
from datetime import datetime, timedelta
from pathlib import Path

# Fix Windows console encoding for Unicode
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

DATA_FILE = Path.home() / ".openclaw" / "workspace" / "hackathons.json"

def load_data():
    """Load hackathon data from JSON file"""
    if not DATA_FILE.exists():
        return {"hackathons": []}
    with open(DATA_FILE, 'r') as f:
        return json.load(f)

def save_data(data):
    """Save hackathon data to JSON file"""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def add_hackathon(name, deadline, prize="", requirements=None):
    """Add a new hackathon"""
    data = load_data()
    
    hackathon = {
        "name": name,
        "deadline": deadline,
        "prize": prize,
        "status": "active",
        "checklist": requirements or [],
        "completed": []
    }
    
    data["hackathons"].append(hackathon)
    save_data(data)
    
    print(f"✅ Added: {name}")
    print(f"   Deadline: {deadline}")
    if prize:
        print(f"   Prize: {prize}")
    if requirements:
        print(f"   Checklist: {len(requirements)} items")

def list_hackathons():
    """List all hackathons"""
    data = load_data()
    
    if not data["hackathons"]:
        print("No hackathons tracked yet.")
        return
    
    print(f"\n{'Name':<30} {'Deadline':<12} {'Status':<10} {'Progress'}")
    print("-" * 70)
    
    for h in data["hackathons"]:
        total = len(h["checklist"])
        done = len(h["completed"])
        progress = f"{done}/{total}" if total > 0 else "—"
        print(f"{h['name']:<30} {h['deadline']:<12} {h['status']:<10} {progress}")

def show_status(name):
    """Show detailed status for a hackathon"""
    data = load_data()
    
    hackathon = next((h for h in data["hackathons"] if h["name"].lower() == name.lower()), None)
    
    if not hackathon:
        print(f"❌ Hackathon not found: {name}")
        return
    
    print(f"\n🎯 {hackathon['name']}")
    print(f"   Deadline: {hackathon['deadline']}")
    print(f"   Status: {hackathon['status']}")
    if hackathon.get('prize'):
        print(f"   Prize: {hackathon['prize']}")
    
    print(f"\n📋 Checklist ({len(hackathon['completed'])}/{len(hackathon['checklist'])} complete):")
    
    for i, item in enumerate(hackathon['checklist'], 1):
        status = "✅" if item in hackathon['completed'] else "⬜"
        print(f"   {status} {i}. {item}")

def check_item(name, item_text):
    """Mark a checklist item as complete"""
    data = load_data()
    
    hackathon = next((h for h in data["hackathons"] if h["name"].lower() == name.lower()), None)
    
    if not hackathon:
        print(f"❌ Hackathon not found: {name}")
        return
    
    # Try exact match first
    if item_text in hackathon['checklist']:
        if item_text not in hackathon['completed']:
            hackathon['completed'].append(item_text)
            save_data(data)
            print(f"✅ Checked: {item_text}")
        else:
            print(f"Already completed: {item_text}")
        return
    
    # Try item number
    try:
        idx = int(item_text) - 1
        if 0 <= idx < len(hackathon['checklist']):
            item = hackathon['checklist'][idx]
            if item not in hackathon['completed']:
                hackathon['completed'].append(item)
                save_data(data)
                print(f"✅ Checked: {item}")
            else:
                print(f"Already completed: {item}")
            return
    except ValueError:
        pass
    
    print(f"❌ Item not found: {item_text}")

def upcoming_hackathons(days=7):
    """Show hackathons due in the next N days"""
    data = load_data()
    
    now = datetime.now()
    cutoff = now + timedelta(days=days)
    
    upcoming = []
    for h in data["hackathons"]:
        try:
            deadline = datetime.strptime(h['deadline'], '%Y-%m-%d')
            if now <= deadline <= cutoff and h['status'] == 'active':
                days_left = (deadline - now).days
                upcoming.append((h, days_left))
        except ValueError:
            continue
    
    if not upcoming:
        print(f"No hackathons due in the next {days} days.")
        return
    
    upcoming.sort(key=lambda x: x[1])
    
    print(f"\n⏰ Upcoming Deadlines (next {days} days):\n")
    for h, days_left in upcoming:
        total = len(h["checklist"])
        done = len(h["completed"])
        progress = f"{done}/{total}" if total > 0 else "—"
        
        urgency = "🚨" if days_left <= 2 else "⚠️" if days_left <= 5 else "📅"
        print(f"{urgency} {h['name']}")
        print(f"   Deadline: {h['deadline']} ({days_left} days left)")
        print(f"   Progress: {progress}\n")

def show_calendar(month=None, year=None):
    """Display a text calendar with hackathons marked"""
    data = load_data()
    
    now = datetime.now()
    month = month or now.month
    year = year or now.year
    
    # Build dict of dates with hackathons and their type
    dates_map = {}  # day -> {R: [], W: [], D: []}
    
    for h in data["hackathons"]:
        # Registration dates
        if h.get('registration_start'):
            try:
                reg_start = datetime.strptime(h['registration_start'], '%Y-%m-%d')
                if reg_start.month == month and reg_start.year == year:
                    day = reg_start.day
                    if day not in dates_map:
                        dates_map[day] = {'R': [], 'W': [], 'D': []}
                    dates_map[day]['R'].append(('R', h['name']))
            except ValueError:
                pass
        
        # Work period start
        if h.get('work_start'):
            try:
                work_start = datetime.strptime(h['work_start'], '%Y-%m-%d')
                if work_start.month == month and work_start.year == year:
                    day = work_start.day
                    if day not in dates_map:
                        dates_map[day] = {'R': [], 'W': [], 'D': []}
                    dates_map[day]['W'].append(('W', h['name']))
            except ValueError:
                pass
        
        # Submission deadline
        try:
            deadline = datetime.strptime(h['deadline'], '%Y-%m-%d')
            if deadline.month == month and deadline.year == year:
                day = deadline.day
                if day not in dates_map:
                    dates_map[day] = {'R': [], 'W': [], 'D': []}
                dates_map[day]['D'].append(('D', h['name']))
        except ValueError:
            continue
    
    # Print calendar header
    print(f"\n{calendar.month_name[month]} {year}\n")
    print("Mo Tu We Th Fr Sa Su")
    
    # Get calendar for the month
    cal = calendar.monthcalendar(year, month)
    
    for week in cal:
        week_str = ""
        for day in week:
            if day == 0:
                week_str += "   "
            else:
                # Pick marker based on priority: D > W > R
                if day in dates_map:
                    if dates_map[day]['D']:
                        marker = "D"
                    elif dates_map[day]['W']:
                        marker = "W"
                    elif dates_map[day]['R']:
                        marker = "R"
                    else:
                        marker = " "
                else:
                    marker = " "
                week_str += f"{day:2}{marker} "
        print(week_str)
    
    # Legend
    print("\n📅 Legend:")
    print("   R = Registration opens/closes")
    print("   W = Work period starts")
    print("   D = Submission deadline")
    
    if dates_map:
        print("\n📆 This month:")
        for day in sorted(dates_map.keys()):
            for marker_type in ['R', 'W', 'D']:
                for marker, h_name in dates_map[day][marker_type]:
                    type_str = "Registration" if marker == 'R' else "Work starts" if marker == 'W' else "Deadline"
                    print(f"   {day:2}{marker} - {h_name} ({type_str})")
    else:
        print("\n(No hackathons this month)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: manager.py <command> [args]")
        print("\nCommands:")
        print("  add <name> <deadline> [prize]")
        print("  list")
        print("  status <name>")
        print("  check <name> <item>")
        print("  upcoming [days]")
        print("  calendar [month] [year]")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 4:
            print("Usage: manager.py add <name> <deadline> [prize]")
            sys.exit(1)
        name = sys.argv[2]
        deadline = sys.argv[3]
        prize = sys.argv[4] if len(sys.argv) > 4 else ""
        add_hackathon(name, deadline, prize)
    
    elif command == "list":
        list_hackathons()
    
    elif command == "status":
        if len(sys.argv) < 3:
            print("Usage: manager.py status <name>")
            sys.exit(1)
        show_status(sys.argv[2])
    
    elif command == "check":
        if len(sys.argv) < 4:
            print("Usage: manager.py check <name> <item>")
            sys.exit(1)
        check_item(sys.argv[2], " ".join(sys.argv[3:]))
    
    elif command == "upcoming":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
        upcoming_hackathons(days)
    
    elif command == "calendar":
        month = int(sys.argv[2]) if len(sys.argv) > 2 else None
        year = int(sys.argv[3]) if len(sys.argv) > 3 else None
        show_calendar(month, year)
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
