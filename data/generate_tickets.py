"""
Sample IT Ticket Data Generator
================================
Generates a realistic CSV of ~2,000 IT support tickets modelled on a
mid-size performing-arts organisation (The Metropolitan Opera style).

Run locally:
    python data/generate_tickets.py

Output: data/it_tickets.csv
Upload this file as a Foundry raw dataset before running transforms.
"""

import csv
import random
import uuid
from datetime import datetime, timedelta

random.seed(42)

# ------------------------------------------------------------------
# Configuration
# ------------------------------------------------------------------
NUM_TICKETS = 2000
START_DATE  = datetime(2024, 1, 1)
END_DATE    = datetime(2025, 3, 1)

DEPARTMENTS = [
    "Box Office",        # heavy password-reset source
    "Production",
    "Stage Management",
    "Orchestra",
    "Costume & Wardrobe",
    "IT",
    "Finance",
    "Marketing",
    "Development",       # fundraising / donor relations
    "HR",
    "Security",
    "Facilities",
]

# (category, subcategory, weight, template_descriptions)
TICKET_TYPES = [
    (
        "Account & Access",
        "Password Reset",
        0.28,                               # 28 % of all tickets
        [
            "I cannot log into my account. Please reset my password.",
            "Locked out of my Windows account after too many attempts.",
            "Password expired and self-service portal is not working.",
            "Forgot password — need urgent reset before tonight's show.",
            "New hire needs initial password set for domain account.",
        ],
    ),
    (
        "Account & Access",
        "VPN / Remote Access",
        0.07,
        [
            "VPN disconnects every 20 minutes on the road.",
            "Cannot connect to VPN from home — error code 691.",
            "Remote desktop slow after VPN connection.",
            "New laptop needs VPN client installed and configured.",
        ],
    ),
    (
        "Network & Connectivity",
        "WiFi Outage",
        0.12,
        [
            "No WiFi in the Green Room — performers cannot access scores.",
            "WiFi dropping intermittently in the costume shop.",
            "Cannot connect to corporate WiFi on my MacBook.",
            "WiFi password changed? Devices keep disconnecting in Studio B.",
            "Box Office printers offline — think it's the network switch.",
        ],
    ),
    (
        "Network & Connectivity",
        "Printer / Peripheral",
        0.08,
        [
            "Printer in Box Office is offline and won't accept jobs.",
            "Ticket printer jammed and error persists after clearing.",
            "Scanner not recognised by ticketing system.",
            "USB receipt printer stopped working mid-shift.",
        ],
    ),
    (
        "Software & Applications",
        "Ticketing System",
        0.11,
        [
            "Tessitura login page throws 500 error.",
            "Cannot print ticket PDFs — Tessitura crashes.",
            "Patron records not saving after edits.",
            "Season subscription batch is stuck in processing.",
            "Credit card terminal not syncing with Tessitura.",
        ],
    ),
    (
        "Software & Applications",
        "Office / Productivity",
        0.09,
        [
            "Outlook calendar invites not syncing to my phone.",
            "Excel file corrupted — cannot open budget spreadsheet.",
            "Teams audio not working during rehearsal video calls.",
            "OneDrive stopped syncing on my laptop.",
            "Word crashes when opening large libretto document.",
        ],
    ),
    (
        "Hardware",
        "Laptop / Desktop",
        0.10,
        [
            "Laptop will not boot — blue screen on startup.",
            "Battery draining extremely fast, laptop dies mid-meeting.",
            "Screen flickering on stage manager's MacBook.",
            "Desktop fan very loud and machine running hot.",
            "Keyboard keys sticking — need replacement.",
        ],
    ),
    (
        "Hardware",
        "Audio / Visual",
        0.06,
        [
            "Stage monitor audio cutting out during rehearsal.",
            "Projector in rehearsal room not displaying correctly.",
            "Microphone pack interference on channel 7.",
            "Digital mixing board lost settings after power outage.",
        ],
    ),
    (
        "Security",
        "Phishing / Suspicious Email",
        0.05,
        [
            "Received suspicious email asking for W-2 info — is it real?",
            "Clicked a link in an email that looked odd — should I be worried?",
            "Getting lots of spam from external addresses.",
            "Possible phishing attack targeting Box Office staff.",
        ],
    ),
    (
        "Onboarding",
        "New Hire Setup",
        0.04,
        [
            "New stage manager starts Monday — needs laptop, email, and badge.",
            "Intern account not created yet — starts today.",
            "New orchestra musician needs remote access configured.",
            "Transfer from Chicago office — need account migrated.",
        ],
    ),
]

PRIORITIES   = ["Low", "Medium", "High", "Critical"]
PRIORITY_W   = [0.30, 0.45, 0.18, 0.07]
STATUSES     = ["Open", "In Progress", "Resolved", "Closed"]
STATUS_W     = [0.10, 0.15, 0.35, 0.40]

AGENTS = [
    "alex.rivera@metopera.org",
    "jamie.chen@metopera.org",
    "morgan.patel@metopera.org",
    "taylor.brooks@metopera.org",
    "sam.washington@metopera.org",
]

FIRST_NAMES = ["Alice","Bob","Carlos","Diana","Ethan","Fiona","George",
               "Hannah","Ivan","Julia","Kevin","Laura","Marco","Nina",
               "Oscar","Priya","Quinn","Rachel","Simon","Tina","Uma",
               "Victor","Wendy","Xander","Yuki","Zoe"]
LAST_NAMES  = ["Smith","Johnson","Williams","Brown","Jones","Garcia",
               "Miller","Davis","Rodriguez","Martinez","Hernandez",
               "Lopez","Gonzalez","Wilson","Anderson","Thomas","Taylor",
               "Moore","Jackson","Martin","Lee","Thompson","White","Harris"]

def random_date(start, end):
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))

def build_email(first, last, domain="metopera.org"):
    return f"{first.lower()}.{last.lower()}@{domain}"

def resolve_time(priority, status):
    """Return resolution time in hours based on priority and whether resolved."""
    if status in ("Open", "In Progress"):
        return None
    base = {"Critical": 2, "High": 8, "Medium": 24, "Low": 72}[priority]
    return round(base * random.uniform(0.5, 3.0), 1)

# ------------------------------------------------------------------
# Generate tickets
# ------------------------------------------------------------------
weights = [t[2] for t in TICKET_TYPES]
total_w  = sum(weights)
norm_w   = [w / total_w for w in weights]

rows = []
for _ in range(NUM_TICKETS):
    ticket_type = random.choices(TICKET_TYPES, weights=norm_w, k=1)[0]
    category, subcategory, _, descriptions = ticket_type

    first = random.choice(FIRST_NAMES)
    last  = random.choice(LAST_NAMES)
    dept  = random.choice(DEPARTMENTS)

    # Box Office submits ~3x more password resets
    if subcategory == "Password Reset" and random.random() < 0.45:
        dept = "Box Office"
    # WiFi complaints skew toward Production / Stage Management
    if subcategory == "WiFi Outage" and random.random() < 0.50:
        dept = random.choice(["Production", "Stage Management", "Orchestra"])

    created_at = random_date(START_DATE, END_DATE)
    priority   = random.choices(PRIORITIES, weights=PRIORITY_W, k=1)[0]
    status     = random.choices(STATUSES,   weights=STATUS_W,   k=1)[0]
    res_hours  = resolve_time(priority, status)

    rows.append({
        "ticket_id":           str(uuid.uuid4()),
        "created_at":          created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "submitter_name":      f"{first} {last}",
        "submitter_email":     build_email(first, last),
        "department":          dept,
        "category":            category,
        "subcategory":         subcategory,
        "priority":            priority,
        "status":              status,
        "assigned_agent":      random.choice(AGENTS) if status != "Open" else "",
        "description":         random.choice(descriptions),
        "resolution_hours":    res_hours if res_hours is not None else "",
        "satisfaction_score":  random.randint(1, 5) if status == "Closed" else "",
    })

# Sort chronologically
rows.sort(key=lambda r: r["created_at"])

out_path = "data/it_tickets.csv"
fieldnames = list(rows[0].keys())
with open(out_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {len(rows)} tickets to {out_path}")

# Quick sanity stats
from collections import Counter
cats = Counter(r["subcategory"] for r in rows)
print("\nTop subcategories:")
for sub, cnt in cats.most_common(5):
    print(f"  {sub:30s} {cnt:4d}  ({cnt/NUM_TICKETS*100:.1f}%)")
