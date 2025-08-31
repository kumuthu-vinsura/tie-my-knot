# This script generates a unique RSVP token for each family in guests.csv and adds it as a new column.
import csv, secrets
infile = 'data/guests.csv'
outfile = 'data/guests.csv'
rows = []
with open(infile, newline='', encoding='utf-8') as f:
    reader = list(csv.DictReader(f))
    for row in reader:
        row['token'] = secrets.token_urlsafe(8)
        rows.append(row)
fieldnames = list(rows[0].keys())
with open(outfile, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
print('Tokens added.')
