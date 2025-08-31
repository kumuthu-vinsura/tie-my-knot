
# Wedding Seating Portal + Algorithm (Flask Blueprint Architecture)

This is a modular Flask app with a robust **group-aware, family-intact seating algorithm**.
It lets guests confirm attendance (RSVP) **up to a per-family limit**, locks their **group** from edits,
and assigns tables **without splitting a family across different tables** or allows splitting when necessary.

## Features
- **Modular Flask Architecture** using Blueprints
- Load **tables** from `data/tables.json`
- Load **families** from `data/guests.csv` (export from Google Sheets works)
- Guests' **group is immutable** in the UI; **RSVP** is editable but clamped to `max_allowed`
- **Algorithm**: First-Fit Decreasing within each group; can split families across tables if needed
- **Locked seating** via `locked_table_id` per family (optional)
- **Unique RSVP tokens** for secure family access
- Export current assignment as `data/assignment.csv`

## Project Structure
```
tie-my-knot/
├── app/                    # Main application package
│   ├── __init__.py         # App factory and setup
│   ├── seating/            # Seating blueprint 
│   │   ├── __init__.py
│   │   ├── models.py       # Data models and algorithm
│   │   ├── routes.py       # Route handlers
│   │   └── export.py       # CSV export functionality
│   ├── static/             # Static files (CSS, JS)
│   │   └── style.css
│   ├── templates/          # Jinja2 templates
│   │   ├── index.html      # Admin dashboard
│   │   └── rsvp_token.html # RSVP form
│   └── utils/              # Utility modules
│       ├── __init__.py
│       ├── data.py         # Data loading/saving
│       └── gsheets.py      # Google Sheets integration
├── config.py               # Configuration settings
├── data/                   # Data files
│   ├── guests.csv          # Family information
│   ├── tables.json         # Table definitions
│   ├── responses.json      # RSVP responses
│   └── assignment.csv      # Generated assignments
├── migrations/             # Database migrations (if used)
├── run.py                  # App entry point
├── scripts/                # Utility scripts
│   └── add_tokens.py       # Generate RSVP tokens
├── requirements.txt        # Dependencies
└── tests/                  # Test directory
```

This is a small, no-build Flask app with a robust **group-aware, family-intact seating algorithm**.
It lets guests confirm attendance (RSVP) **up to a per-family limit**, locks their **group** from edits,
and assigns tables **without splitting a family across different tables**. Worst case, family members can sit on
separate chairs **within the same table** (contiguity not enforced).

## Features
- Load **tables** from `data/tables.json`
- Load **families** from `data/guests.csv` (export from Google Sheets works)
- Guests’ **group is immutable** in the UI; **RSVP** is editable but clamped to `max_allowed`
- **Algorithm**: First-Fit Decreasing within each group; keeps families together on a single table, no cross-table split
- **Locked seating** via `locked_table_id` per family (optional)
- Export current assignment as `data/assignment.csv`

## Quick Start

### 1) Setup (macOS-friendly)
```bash
# using python3
python3 -m venv .venv
source .venv/bin/activate
pip install flask
```

### 2) Run
```bash
export FLASK_APP=app.py
python app.py
# Visit http://localhost:5000
```

Your data lives in `data/`. Edit `tables.json` and `guests.csv` while the server is stopped.

## Data Format

### `data/tables.json`
```json
[
  {"id":"T1","name":"Bride Family - 1","group":"Bride Family","capacity":8,"reserved":0,"locked":false}
]
```
- `group` is the group this table serves (e.g., "Bride Family", "Groom Family", "Friends").
- `capacity` is total seats; `reserved` reduces available seats (e.g., for decor).
- `locked` is informational in this minimal app.

### `data/guests.csv`
```csv
id,primary_contact,group,max_allowed,rsvp_count,locked_table_id
F001,Perera Family,Bride Family,5,4,
```
- `group` is **immutable in the UI**.
- `rsvp_count` may be changed **up to** `max_allowed` (clamped).
- `locked_table_id` (optional) forces the family to a specific table (must be in same `group`).

> Tip: You can keep the master list in Google Sheets and **Download as CSV** to `data/guests.csv`.

## Algorithm (Guide)

**Goal:** Seat each family on **one table** within their **group** without splitting across tables.  
If a family doesn't fit in any table of their group, we **report a conflict** (add capacity or adjust limits).

**Steps (per group):**
1. **Clamp** each family's `rsvp_count` to `[0, max_allowed]`.
2. Sort families by `rsvp_count` **descending** (First-Fit Decreasing heuristic).
3. Sort tables by **remaining capacity** (descending).
4. For each family:
   - If `locked_table_id` is set, try that table; if insufficient capacity → conflict.
   - Otherwise, place the family into the first table with enough remaining seats.
5. Families with `rsvp_count = 0` are marked "no seats required".
6. Produce a **fill report** and a **conflict list**.

**Why First-Fit Decreasing?**
- Larger families get seats first, reducing fragmentation.
- It's fast and gets near-optimal packings for bin-packing-like problems.

**Hard Constraints Enforced**
- ✅ Family cannot be split across different tables.
- ✅ Must seat inside the **same group**.
- ✅ Group is immutable in the portal.
- ✅ RSVP cannot exceed `max_allowed`.

**Soft Policy**
- Chairs within a table do not need to be contiguous.

**Conflict Handling**
If a family doesn't fit inside its group's tables:
- Increase capacity of a table in that group (or add a new one).
- Lower the family's `rsvp_count` (but never below actual attendees).
- Temporarily change `group` **only by an admin** (not supported in UI in this minimal app).

## Google Sheets (Optional)
Use Sheets as your source of truth and export to CSV.  
If you want **automatic** sync, create a service account and use `gspread` to read a sheet and write `data/guests.csv`.

Example (pseudo-code):
```python
import gspread, csv
from google.oauth2.service_account import Credentials
creds = Credentials.from_service_account_file("service_account.json", scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
gc = gspread.authorize(creds)
sh = gc.open_by_key("YOUR_SHEET_ID")
ws = sh.worksheet("Guests")
rows = ws.get_all_records()
# Write to data/guests.csv with desired headers
```

## Export
Use the "Export Current Assignment (CSV)" link on the homepage. Output is saved to `data/assignment.csv`.

## Notes
- This is intentionally minimal (no DB). If you want multi-user & history, plug in SQLite.
- To support per-seat layout visuals, add a `seats` array to each table and display a heat map.
- To support QR / check-in, add a `check_in_code` per family and a `/checkin` endpoint.
