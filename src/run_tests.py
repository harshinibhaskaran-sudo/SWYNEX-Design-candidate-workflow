"""Runs the validation cases and fills validation/validation-results.csv.

Usage:  python src/run_tests.py
The 'observed' column is produced by running the real code, and pass_fail is computed
by comparing expected with observed, so nothing is marked as passed by hand.
"""
import csv, hashlib, json, tempfile
from pathlib import Path
from validate import load_schema, validate_record, read_csv, ROOT
from workflow import load_workflow, attempt_transition, allowed_actions, next_states
import run_pipeline

INPUT = ROOT / "input" / "practice-data.csv"
WF, SCHEMA = load_workflow(), load_schema()
_, ROWS = read_csv(INPUT)
BY_ID = {r["application_id"]: r for r in ROWS}


def fmt(res):
    return f"{res['result']}: {res['code']}" + (f" ({res['from']}->{res['to']})" if res["result"] == "ALLOWED" else "")


def t_normal():       # recruiter closes a pending application they are assigned to
    return fmt(attempt_transition(BY_ID["APPLICATION-0001"], "recruiter", "close_decision", WF))

def t_empty():        # header-only CSV
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "empty.csv"
        p.write_text(",".join(SCHEMA["required"]) + "\n", encoding="utf-8")
        return run_pipeline.run(p, out_dir=d)["message"]

def t_violation():    # a read-only 'viewer' tries to close a pending application
    return fmt(attempt_transition(BY_ID["APPLICATION-0002"], "viewer", "close_decision", WF))

def t_bad_state():    # start review on an already-closed application
    return fmt(attempt_transition(BY_ID["APPLICATION-0004"], "recruiter", "start_review", WF))

def t_wrong_party():  # an agent tries to withdraw an application whose party is 'owner'
    return fmt(attempt_transition(BY_ID["APPLICATION-0001"], "agent", "withdraw", WF))

def t_no_recruiter(): # recruiter acts on a record whose reviewer_role is 'viewer'
    return fmt(attempt_transition(BY_ID["APPLICATION-0021"], "recruiter", "close_decision", WF))

def t_withdraw():     # owner withdraws their own open application
    return fmt(attempt_transition(BY_ID["APPLICATION-0016"], "owner", "withdraw", WF))

def t_missing_field():
    rec = dict(BY_ID["APPLICATION-0001"]); rec["status"] = ""
    errs, _ = validate_record(rec, SCHEMA)
    return "INVALID: " + errs[0] if errs else "VALID"

def t_unknown_status():
    rec = dict(BY_ID["APPLICATION-0001"]); rec["status"] = "archived"
    errs, _ = validate_record(rec, SCHEMA)
    return "INVALID: status not in allowed list" if any(e.startswith("status") for e in errs) else "VALID"

def t_full_run():
    with tempfile.TemporaryDirectory() as d:
        before = hashlib.sha256(INPUT.read_bytes()).hexdigest()
        r = run_pipeline.run(INPUT, out_dir=d)
        after = hashlib.sha256(INPUT.read_bytes()).hexdigest()
        return f"records={r['n_rows']}; errors={r['n_err']}; date_warnings={r['n_warn']}; input_unchanged={before == after}"

def t_json_matches_csv():
    js = json.loads((ROOT / "input" / "mock-input.json").read_text(encoding="utf-8"))
    return f"identical={js == ROWS}; json_records={len(js)}; csv_records={len(ROWS)}"

def t_permission_aware_actions():
    # A requester with a viewer reviewer has no transition permissions.
    read_only = {"status": "pending", "role": "requester", "reviewer_role": "viewer"}
    # An owner with a recruiter reviewer may withdraw or close the decision.
    assigned = {"status": "pending", "role": "owner", "reviewer_role": "recruiter"}
    return (f"read_only_actions={allowed_actions(read_only, WF)}; "
            f"read_only_next={next_states(read_only, WF)}; "
            f"assigned_actions={allowed_actions(assigned, WF)}; "
            f"assigned_next={next_states(assigned, WF)}")

CASES = [
 ("T01", "Normal input: recruiter closes pending APPLICATION-0001", "ALLOWED: ok (pending->closed)", t_normal),
 ("T02", "Missing or empty input: header-only CSV", "REJECTED: no data rows in input", t_empty),
 ("T03", "Constraint violation: viewer (read-only) tries close_decision on APPLICATION-0002", "DENIED: role_not_permitted", t_violation),
 ("T04", "Invalid transition: start_review on closed APPLICATION-0004", "DENIED: invalid_from_state", t_bad_state),
 ("T05", "Wrong party: agent withdraws APPLICATION-0001 (party is owner)", "DENIED: actor_not_assigned", t_wrong_party),
 ("T06", "No recruiter assigned: recruiter acts on APPLICATION-0021 (reviewer_role=viewer)", "DENIED: actor_not_assigned", t_no_recruiter),
 ("T07", "Owner withdraws own open APPLICATION-0016", "ALLOWED: ok (open->closed)", t_withdraw),
 ("T08", "Missing field: status is empty", "INVALID: status: missing or empty", t_missing_field),
 ("T09", "Unknown status value 'archived'", "INVALID: status not in allowed list", t_unknown_status),
 ("T10", "Full practice file run (24 rows); original must stay unchanged", "records=24; errors=0; date_warnings=24; input_unchanged=True", t_full_run),
 ("T11", "mock-input.json equals practice-data.csv", "identical=True; json_records=24; csv_records=24", t_json_matches_csv),
 ("T12", "Actions and next states respect the roles assigned to each record",
  "read_only_actions=[]; read_only_next=[]; assigned_actions=['close_decision', 'request_info', 'withdraw']; assigned_next=['closed', 'open']",
  t_permission_aware_actions),
]

if __name__ == "__main__":
    out = ROOT / "validation"
    rows, log = [], []
    for tid, name, expected, fn in CASES:
        observed = fn()
        ok = observed == expected
        rows.append({"test_id": tid, "test_case": name, "expected": expected, "observed": observed,
                     "pass_fail": "PASS" if ok else "FAIL",
                     "evidence": f"test-log.txt section {tid}"})
        log.append(f"[{tid}] {name}\n  expected: {expected}\n  observed: {observed}\n  result  : {'PASS' if ok else 'FAIL'}\n")
    with open(out / "validation-results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["test_id","test_case","expected","observed","pass_fail","evidence"])
        w.writeheader(); w.writerows(rows)
    (out / "test-log.txt").write_text("\n".join(log), encoding="utf-8")
    print("\n".join(log))
    print(f"{sum(r['pass_fail']=='PASS' for r in rows)}/{len(rows)} passed")
