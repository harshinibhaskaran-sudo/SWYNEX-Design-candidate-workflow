"""Original input -> working output.

Usage:  python src/run_pipeline.py [path/to/input.csv]

Reads the CSV (never edits it), validates it, and writes:
  output/working-output.csv      original 5 columns UNCHANGED + 5 new columns
  output/data-quality-report.txt human-readable summary
"""
import csv, json, sys
from collections import Counter
from pathlib import Path
from validate import load_schema, validate_file, ROOT
from workflow import load_workflow, allowed_actions, next_states


def run(input_path, out_dir=None):
    out_dir = Path(out_dir) if out_dir else ROOT / "output"
    out_dir.mkdir(exist_ok=True)
    schema, wf = load_schema(), load_workflow()
    res = validate_file(input_path, schema)

    if res["missing_columns"]:
        return {"ok": False, "message": f"REJECTED: missing columns {res['missing_columns']}"}
    if res["n_rows"] == 0:
        return {"ok": False, "message": "REJECTED: no data rows in input"}

    cols = list(schema["required"]) + ["valid", "allowed_actions", "next_states",
                                       "recruiter_assigned", "data_quality_flags"]
    n_err = n_warn = n_unassigned = 0
    with open(out_dir / "working-output.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in res["rows"]:
            rec, errs, warns = r["record"], r["errors"], r["warnings"]
            valid = not errs
            has_rec = rec.get("reviewer_role") == "recruiter"
            flags = errs + warns
            if valid and not has_rec:
                flags.append("reviewer_role: no recruiter assigned, review actions blocked")
                n_unassigned += 1
            n_err += bool(errs); n_warn += bool(warns)
            row = {k: rec.get(k, "") for k in schema["required"]}   # original values, untouched
            row.update({
                "valid": "yes" if valid else "no",
                "allowed_actions": "|".join(allowed_actions(rec, wf)) if valid else "",
                "next_states": "|".join(next_states(rec, wf)) if valid else "",
                "recruiter_assigned": "yes" if has_rec else "no",
                "data_quality_flags": "; ".join(flags),
            })
            w.writerow(row)

    recs = [r["record"] for r in res["rows"]]
    # Prefer a repository-relative path so the report is reproducible on another machine.
    try:
        display_input_path = Path(input_path).resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        display_input_path = Path(input_path).name

    lines = [
        "DATA QUALITY REPORT (synthetic practice data)",
        f"Input file        : {display_input_path}",
        f"Records           : {res['n_rows']}",
        f"Records with errors   : {n_err}",
        f"Records with warnings : {n_warn}  (submitted_date is not ISO format; values left unchanged)",
        f"No recruiter assigned : {n_unassigned}  (reviewer_role = viewer)",
        f"Status counts     : {dict(Counter(r.get('status') for r in recs))}",
        f"Role counts       : {dict(Counter(r.get('role') for r in recs))}",
        f"Reviewer counts   : {dict(Counter(r.get('reviewer_role') for r in recs))}",
    ]
    (out_dir / "data-quality-report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"ok": True, "message": "\n".join(lines), "n_rows": res["n_rows"],
            "n_err": n_err, "n_warn": n_warn, "n_unassigned": n_unassigned}


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "input" / "practice-data.csv")
    print(run(src)["message"])
