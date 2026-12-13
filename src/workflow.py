"""Workflow engine: loads workflow.json and decides if a transition is allowed."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_workflow(path=None):
    path = Path(path) if path else ROOT / "workflow" / "workflow.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def assigned_actors(record, wf):
    """Return only the candidate-side and reviewer-side roles assigned to this record."""
    actors = []
    candidate_role = record.get("role")
    reviewer_role = record.get("reviewer_role")
    if candidate_role in wf.get("candidate_side_roles", []):
        actors.append(candidate_role)
    if reviewer_role in wf.get("recruiter_side_roles", []):
        actors.append(reviewer_role)
    return actors


def available_transitions(record, wf):
    """Transitions available from the current state to actors assigned to this record."""
    state = record.get("status")
    actors = set(assigned_actors(record, wf))
    return [
        t for t in wf["transitions"]
        if t["from"] == state and actors.intersection(t["allowed_actors"])
    ]


def allowed_actions(record, wf):
    """List actions permitted to the parties actually assigned to this record."""
    return sorted({t["action"] for t in available_transitions(record, wf)})


def next_states(record, wf):
    """List states reachable by the parties actually assigned to this record."""
    return sorted({t["to"] for t in available_transitions(record, wf)})


def attempt_transition(record, actor, action, wf):
    """Try to apply `action` by `actor` to `record`.

    Returns a dict: {"result": "ALLOWED"|"DENIED", "code": ..., "from": ..., "to": ...}
    Checks run in this order:
      1. action exists from the current state        -> invalid_from_state
      2. actor is a permitted role for that action   -> role_not_permitted
      3. actor is the party actually on this record  -> actor_not_assigned
    """
    state = record["status"]
    matching = [t for t in wf["transitions"] if t["action"] == action]
    if not matching:
        return {"result": "DENIED", "code": "unknown_action", "from": state, "to": None}

    candidates = [t for t in matching if t["from"] == state]
    if not candidates:
        return {"result": "DENIED", "code": "invalid_from_state", "from": state, "to": None}
    t = candidates[0]

    if actor not in t["allowed_actors"]:
        return {"result": "DENIED", "code": "role_not_permitted", "from": state, "to": t["to"]}

    # The actor must be the party recorded on this application
    if actor in wf["candidate_side_roles"]:
        assigned = record["role"]
    else:
        assigned = record["reviewer_role"]
    if actor != assigned:
        return {"result": "DENIED", "code": "actor_not_assigned", "from": state, "to": t["to"]}

    return {"result": "ALLOWED", "code": "ok", "from": state, "to": t["to"]}
