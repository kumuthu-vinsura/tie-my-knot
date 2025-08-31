from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import copy

@dataclass
class Table:
    id: str
    name: str
    group: str
    capacity: int
    reserved: int = 0  # chairs intentionally kept empty (e.g., decor/photographers)
    locked: bool = False

    @property
    def effective_capacity(self) -> int:
        return max(0, self.capacity - self.reserved)

@dataclass
class Family:
    id: str
    primary_contact: str
    group: str
    max_allowed: int
    rsvp_count: int
    locked_table_id: Optional[str] = None  # if pre-assigned/locked by planner
    token: Optional[str] = None  # for RSVP link

    def clamp_rsvp(self):
        if self.rsvp_count > self.max_allowed:
            self.rsvp_count = self.max_allowed
        if self.rsvp_count < 0:
            self.rsvp_count = 0

Assignment = Dict[str, str]  # family_id -> table_id

class SeatingError(Exception):
    pass

def group_by(items, key):
    out = {}
    for it in items:
        out.setdefault(key(it), []).append(it)
    return out


def assign_seats(tables: List[Table], families: List[Family]) -> Tuple[Dict[str, list], Dict]:
    """
    Improved: Seat families by group using First-Fit Decreasing (by RSVP size) into tables matching the same group.
    If a family cannot fit in a single table, split them across multiple tables in the same group.
    Returns (assignment, report) where assignment is family_id -> list of (table_id, count) tuples.
    """
    tables = copy.deepcopy(tables)
    families = copy.deepcopy(families)
    for fam in families:
        fam.clamp_rsvp()
    tables_by_group = group_by(tables, lambda t: t.group)
    fams_by_group = group_by(families, lambda f: f.group)
    assignment = {}  # family_id -> list of (table_id, count)
    conflicts = []
    remaining_seats = {t.id: t.effective_capacity for t in tables}
    table_lookup = {t.id: t for t in tables}
    # Handle locked families first (no splitting for locked)
    locked_first = [f for f in families if f.locked_table_id]
    for fam in locked_first:
        tid = fam.locked_table_id
        t = table_lookup.get(tid)
        if t is None or t.group != fam.group:
            conflicts.append({
                "type": "LOCKED_TABLE_MISMATCH",
                "family_id": fam.id,
                "family": fam.primary_contact,
                "family_group": fam.group,
                "table_id": tid,
                "table_group": t.group if t else "UNKNOWN",
            })
            continue
        avail = remaining_seats.get(tid, 0)
        if avail < fam.rsvp_count:
            conflicts.append({
                "type": "LOCKED_TABLE_OVERFLOW",
                "family_id": fam.id,
                "family": fam.primary_contact,
                "rsvp_count": fam.rsvp_count,
                "table_id": tid,
                "table_name": t.name,
                "available": avail,
            })
            continue
        assignment[fam.id] = [(tid, fam.rsvp_count)]
        remaining_seats[tid] -= fam.rsvp_count

    # Then process non-locked families for each group
    for group, fams in fams_by_group.items():
        # Process largest RSVP families first within each group (First-Fit Decreasing)
        fams = [f for f in fams if not f.locked_table_id]
        fams.sort(key=lambda f: f.rsvp_count, reverse=True)
        tables_for_group = tables_by_group.get(group, [])
        # Filter to tables that are not locked
        tables_for_group = [t for t in tables_for_group if not t.locked]
        if not tables_for_group and fams:
            for fam in fams:
                conflicts.append({
                    "type": "NO_TABLES_FOR_GROUP",
                    "family_id": fam.id,
                    "family": fam.primary_contact,
                    "family_group": fam.group,
                })
            continue
        for fam in fams:
            assigned = False
            # ENHANCED: Allow splitting family across multiple tables
            remaining_to_seat = fam.rsvp_count
            split_assignments = []
            # First try to seat the whole family at a single table
            for t in tables_for_group:
                if remaining_seats[t.id] >= remaining_to_seat:
                    # Perfect! Entire family can sit together
                    split_assignments.append((t.id, remaining_to_seat))
                    remaining_seats[t.id] -= remaining_to_seat
                    remaining_to_seat = 0
                    assigned = True
                    break
            # If can't seat together, try to split across tables
            if not assigned and remaining_to_seat > 0:
                # Sort tables by available capacity for optimal filling
                available_tables = [(t.id, remaining_seats[t.id]) for t in tables_for_group 
                                    if remaining_seats[t.id] > 0]
                available_tables.sort(key=lambda x: x[1], reverse=True)
                for tid, avail in available_tables:
                    if avail > 0:
                        to_seat_here = min(avail, remaining_to_seat)
                        split_assignments.append((tid, to_seat_here))
                        remaining_seats[tid] -= to_seat_here
                        remaining_to_seat -= to_seat_here
                        if remaining_to_seat == 0:
                            assigned = True
                            break
            # Record the assignment or conflict
            if assigned:
                assignment[fam.id] = split_assignments
            else:
                # Couldn't fully seat this family
                conflicts.append({
                    "type": "NOT_ENOUGH_SEATS",
                    "family_id": fam.id,
                    "family": fam.primary_contact,
                    "family_group": fam.group,
                    "rsvp_count": fam.rsvp_count,
                    "seated_count": fam.rsvp_count - remaining_to_seat,
                    "shortage": remaining_to_seat,
                })
                # Assign what we could
                if split_assignments:
                    assignment[fam.id] = split_assignments
    report = {
        "conflicts": conflicts,
        "remaining_seats": remaining_seats,
    }
    return assignment, report

def assign_seats_with_locked(tables, families, responses, updating_token=None, updating_rsvp=None):
    """
    Assign seats, but respect locked assignments from responses (JSON).
    If updating_token and updating_rsvp are provided, use that RSVP for the given token/family.
    """
    import copy
    tables = copy.deepcopy(tables)
    families = copy.deepcopy(families)
    # Map token to family
    fam_by_token = {getattr(f, 'token', None): f for f in families}
    # Apply locked RSVPs from responses
    for token, resp in responses.items():
        fam = fam_by_token.get(token)
        if not fam:
            continue
        if updating_token and token == updating_token:
            fam.rsvp_count = updating_rsvp
        else:
            try:
                fam.rsvp_count = int(resp.get('rsvp_count', fam.rsvp_count))
            except Exception:
                pass
        # Lock table assignment for this family
        table_assignments = resp.get('table_assignments', [])
        if table_assignments and len(table_assignments) == 1:
            # Only set locked_table_id if the family is assigned to exactly one table
            # This maintains the constraint that a family locked to a table must be fully seated at that table
            tid, _ = table_assignments[0]
            fam.locked_table_id = tid
    # Now run the normal assignment, which will respect locked_table_id
    return assign_seats(tables, families)
