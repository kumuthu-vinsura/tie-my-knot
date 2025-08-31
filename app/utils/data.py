import os
import json
import csv
from typing import List, Dict
from app.seating.models import Table, Family

DATA_DIR = os.environ.get("DATA_DIR", "data")
TABLES_PATH = os.path.join(DATA_DIR, "tables.json")
GUESTS_PATH = os.path.join(DATA_DIR, "guests.csv")
RESPONSES_PATH = os.path.join(DATA_DIR, "responses.json")


def load_tables() -> List[Table]:
    with open(TABLES_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Table(**t) for t in raw]


def load_families() -> List[Family]:
    fams = []
    with open(GUESTS_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            fams.append(Family(
                id=row["id"],
                primary_contact=row["primary_contact"],
                group=row["group"],
                max_allowed=int(row["max_allowed"]),
                rsvp_count=int(row["rsvp_count"]),
                locked_table_id=(row.get("locked_table_id") or None),
                token=row.get("token")
            ))
    return fams


def save_families(families: List[Family]):
    fieldnames = ["id","primary_contact","group","max_allowed","rsvp_count","locked_table_id","token"]
    with open(GUESTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for fam in families:
            w.writerow({
                "id": fam.id,
                "primary_contact": fam.primary_contact,
                "group": fam.group,
                "max_allowed": fam.max_allowed,
                "rsvp_count": fam.rsvp_count,
                "locked_table_id": fam.locked_table_id or "",
                "token": fam.token or ""
            })


def load_responses() -> Dict:
    if not os.path.exists(RESPONSES_PATH):
        return {}
    with open(RESPONSES_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_responses(responses: Dict):
    with open(RESPONSES_PATH, 'w', encoding='utf-8') as f:
        json.dump(responses, f, indent=2)
