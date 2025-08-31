"""
Optional helper: sync Google Sheet -> data/guests.csv

Usage:
  pip install gspread google-auth
  python -m app.utils.gsheets --sheet-id <SHEET_ID> --worksheet "Guests" --creds service_account.json
"""
import argparse, csv, os
try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    gspread = None
    Credentials = None

def sync_gsheets(sheet_id, worksheet="Guests", creds="service_account.json", out="data/guests.csv"):
    if gspread is None:
        raise SystemExit("Please install deps first: pip install gspread google-auth")

    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = Credentials.from_service_account_file(creds, scopes=scopes)
    gc = gspread.authorize(creds)

    sh = gc.open_by_key(sheet_id)
    ws = sh.worksheet(worksheet)
    rows = ws.get_all_records()

    fieldnames = ["id", "primary_contact", "group", "max_allowed", "rsvp_count", "locked_table_id"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})
    
    return len(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet-id", required=True)
    parser.add_argument("--worksheet", default="Guests")
    parser.add_argument("--creds", default="service_account.json")
    parser.add_argument("--out", default="data/guests.csv")
    args = parser.parse_args()

    rows = sync_gsheets(args.sheet_id, args.worksheet, args.creds, args.out)
    print(f"Synced {rows} rows from Google Sheet to {args.out}")

if __name__ == "__main__":
    main()
