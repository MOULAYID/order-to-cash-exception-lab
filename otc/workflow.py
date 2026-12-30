"""Local simulated workflow with optimistic concurrency and immutable history."""

from uuid import uuid4
from .analytics import rows

TRANSITIONS = {
    "New": {"Assigned"},
    "Assigned": {"Investigating", "Escalated"},
    "Investigating": {"Resolved", "Escalated", "Assigned"},
    "Escalated": {"Investigating", "Resolved"},
    "Resolved": {"Investigating"},
}
OWNERS = {
    "Order desk",
    "Inventory",
    "Logistics",
    "Billing",
    "Credit control",
    "Operations lead",
}


def update(con, exception_id, status, assignee, note, version):
    if not isinstance(note, str) or len(note.strip()) < 3 or len(note) > 500:
        raise ValueError("Add a meaningful note (3–500 characters).")
    if assignee not in OWNERS:
        raise ValueError("Choose a known team.")
    if type(version) is not int:
        raise ValueError("Version must be an integer.")
    con.execute("BEGIN TRANSACTION")
    try:
        if not con.execute(
            "SELECT 1 FROM exceptions WHERE exception_id=?", [exception_id]
        ).fetchone():
            raise ValueError("Unknown exception.")
        prev = con.execute(
            "SELECT status,version FROM workflow WHERE exception_id=?", [exception_id]
        ).fetchone() or ("New", 0)
        if prev[1] != version:
            raise ValueError("Case changed; refresh before saving.")
        if status not in TRANSITIONS[prev[0]]:
            raise ValueError(f"Cannot move from {prev[0]} to {status}.")
        con.execute(
            "INSERT OR REPLACE INTO workflow VALUES (?,?,?,?,?)",
            [exception_id, status, assignee, note.strip(), version + 1],
        )
        con.execute(
            "INSERT INTO resolution_history VALUES (?, ?, current_timestamp, ?, ?, ?, ?, ?)",
            [
                str(uuid4()),
                exception_id,
                prev[0],
                status,
                assignee,
                note.strip(),
                version + 1,
            ],
        )
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return {"status": status, "version": version + 1}


def history(con, exception_id):
    return rows(
        con,
        "SELECT changed_at,old_status,new_status,assignee,note,version FROM resolution_history WHERE exception_id=? ORDER BY version",
        [exception_id],
    )
