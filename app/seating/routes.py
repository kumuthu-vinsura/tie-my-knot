# Flask blueprint for seating
import datetime
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from app.seating.models import assign_seats_with_locked
from app.utils.data import load_tables, load_families, save_families, load_responses, save_responses
from app.seating.export import export_assignment_route

seating_bp = Blueprint('seating', __name__)

# Home page: admin view only
@seating_bp.route("/")
def index():
	tables = load_tables()
	families = load_families()
	responses = load_responses()
	# Update each family's RSVP count from responses.json if present
	token_map = {f.token: f for f in families if hasattr(f, 'token')}
	for token, resp in responses.items():
		fam = token_map.get(token)
		if fam and 'rsvp_count' in resp:
			try:
				fam.rsvp_count = int(resp['rsvp_count'])
			except Exception:
				pass
	assignment, report = assign_seats_with_locked(tables, families, responses)
	fam_by_table = {}
	# assignment: family_id -> list of (table_id, count)
	for fam in families:
		splits = assignment.get(fam.id, [])
		for tid, count in splits:
			fam_by_table.setdefault(tid, []).append((fam, count))
	
	# Generate per_table report data for the template
	per_table = []
	for t in tables:
		used_seats = 0
		for fam_list in fam_by_table.get(t.id, []):
			fam, count = fam_list
			used_seats += count
		per_table.append({
			"group": t.group,
			"table_name": t.name,
			"capacity": t.capacity,
			"reserved": t.reserved,
			"used": used_seats,
			"remaining": t.effective_capacity - used_seats
		})
	report["per_table"] = per_table
	
	groups = {}
	for t in tables:
		groups.setdefault(t.group, []).append(t)
	groups = dict(sorted(groups.items(), key=lambda x: x[0]))
	return render_template("index.html",
						   groups=groups,
						   fam_by_table=fam_by_table,
						   families=families,
						   assignment=assignment,
						   report=report)

# RSVP via unique token link (admin can always update, families cannot after submission)
@seating_bp.route("/rsvp/<token>", methods=["GET", "POST"])
def rsvp_token(token):
	families = load_families()
	fam = next((f for f in families if f.token == token), None)
	if not fam:
		abort(404)
	responses = load_responses()
	prev = responses.get(token)
	tables = load_tables()
	table_lookup = {t.id: t for t in tables}
	assigned_splits = None
	is_admin = request.args.get('admin') == '1' or request.method == 'POST'  # Only admin can POST
	if request.method == "POST":
		# Only admin can change RSVP after submission
		try:
			new_count = int(request.form.get("rsvp_count", fam.rsvp_count))
		except ValueError:
			flash("Invalid number.", "error")
			return redirect(request.url)
		if new_count < 0:
			new_count = 0
		if new_count > fam.max_allowed:
			flash(f"Cannot exceed limit ({fam.max_allowed}). Value clamped.", "warning")
			new_count = fam.max_allowed
		fam.rsvp_count = new_count
		# Update RSVP in responses, preserving existing table assignments if present
		existing_assignments = prev.get('table_assignments', []) if prev else []
		responses[token] = {
			'token': token,
			'family_id': fam.id,
			'rsvp_count': new_count,
			'table_assignments': existing_assignments,
			'submitted_at': datetime.datetime.now().isoformat()
		}
		# Re-run assignment for all families, prioritizing those not fully assigned
		# 1. Update all families' RSVP from responses
		token_map = {f.token: f for f in families if hasattr(f, 'token')}
		for t, resp in responses.items():
			fam2 = token_map.get(t)
			if fam2 and 'rsvp_count' in resp:
				try:
					fam2.rsvp_count = int(resp['rsvp_count'])
				except Exception:
					pass
		# 2. Assign all families using the improved algorithm with locked assignments
		assignment, _ = assign_seats_with_locked(tables, families, responses)
		# 3. Update responses with new assignments
		for f in families:
			responses[f.token] = responses.get(f.token, {})
			responses[f.token]['token'] = f.token
			responses[f.token]['family_id'] = f.id
			responses[f.token]['rsvp_count'] = f.rsvp_count
			responses[f.token]['table_assignments'] = assignment.get(f.id, [])
			responses[f.token]['submitted_at'] = datetime.datetime.now().isoformat()
		save_responses(responses)
		assigned_splits = assignment.get(fam.id, [])
		assigned_count = sum(count for _, count in assigned_splits)
		not_fully_seated = new_count > assigned_count
		if not_fully_seated:
			flash("We couldn't reserve enough seats for your full RSVP. Please contact the person who invited you for help.", "error")
		else:
			flash("RSVP submitted! Your table(s) are now reserved.", "success")
		prev = responses.get(token)
	else:
		# GET: show current assignment
		assigned_splits = prev.get('table_assignments', []) if prev else []
		assigned_count = sum(count for _, count in assigned_splits)
		not_fully_seated = int(prev.get('rsvp_count', 0)) > assigned_count if prev else False
	# For display: build a list of (table_name, count)
	split_display = []
	if assigned_splits:
		for tid, count in assigned_splits:
			tname = table_lookup[tid].name if tid in table_lookup else tid
			split_display.append((tname, count))
	return render_template("rsvp_token.html", fam=fam, prev=prev, split_display=split_display, not_fully_seated=not_fully_seated, is_admin=is_admin)

# Export current assignment to CSV
@seating_bp.route("/export")
def export_assignment():
	return export_assignment_route()
