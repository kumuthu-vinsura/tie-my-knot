# export_assignment route for seating blueprint
import csv
import io
from flask import Response, make_response
from app.seating.models import assign_seats_with_locked
from app.utils.data import load_tables, load_families, load_responses

# This function will be imported in routes.py
def export_assignment_route():
    tables = load_tables()
    families = load_families()
    responses = load_responses()
    
    # Update each family's RSVP count from responses
    token_map = {f.token: f for f in families if hasattr(f, 'token')}
    for token, resp in responses.items():
        fam = token_map.get(token)
        if fam and 'rsvp_count' in resp:
            try:
                fam.rsvp_count = int(resp['rsvp_count'])
            except Exception:
                pass
    
    assignment, _ = assign_seats_with_locked(tables, families, responses)
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Family", "Contact", "Group", "RSVP Count", "Table", "Seats at Table"])
    
    # Map table IDs to names
    table_map = {t.id: t.name for t in tables}
    
    # Write each family's assignment
    for fam in families:
        if fam.rsvp_count > 0:
            splits = assignment.get(fam.id, [])
            if not splits:
                # Family with RSVP but no table assignment
                writer.writerow([
                    fam.id, 
                    fam.primary_contact, 
                    fam.group, 
                    fam.rsvp_count, 
                    "UNASSIGNED", 
                    0
                ])
            else:
                for table_id, count in splits:
                    writer.writerow([
                        fam.id, 
                        fam.primary_contact, 
                        fam.group, 
                        fam.rsvp_count, 
                        table_map.get(table_id, table_id), 
                        count
                    ])
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=seating_assignment.csv"
    response.headers["Content-type"] = "text/csv"
    return response
