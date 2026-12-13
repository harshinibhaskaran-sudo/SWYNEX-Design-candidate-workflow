"""Reads input files and validates each record against schema/record.schema.json."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_schema(path=None):
    path = Path(path) if path else ROOT / "schema" / "record.schema.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_csv(path):
    # dtype stays text: nothing is converted or guessed
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


def validate_record(rec, schema):
    """Return (errors, warnings) as lists of strings. Never changes the record."""
    errors, warnings = [], []
    for field, rule in schema["properties"].items():
        bucket = errors if rule.get("x-severity", "error") == "error" else warnings
        value = rec.get(field)
        if value is None or str(value).strip() == "":
            errors.append(f"{field}: missing or empty")   # missing is always an error
            continue
        if "enum" in rule and value not in rule["enum"]:
            bucket.append(f"{field}: '{value}' not in {rule['enum']}")
        if "pattern" in rule and not re.match(rule["pattern"], value):
            bucket.append(f"{field}: '{value}' does not match {rule['pattern']}")
    return errors, warnings


def validate_file(path, schema):
    """Validate a whole CSV. Returns a dict with header problems and per-row results."""
    header, rows = read_csv(path)
    missing_cols = [c for c in schema["required"] if c not in header]
    out = {"header": header, "missing_columns": missing_cols, "n_rows": len(rows), "rows": []}
    seen = set()
    for i, rec in enumerate(rows, start=2):          # line 1 is the header
        errs, warns = validate_record(rec, schema)
        if rec.get("application_id") in seen:
            errs.append("application_id: duplicate")
        seen.add(rec.get("application_id"))
        out["rows"].append({"line": i, "record": rec, "errors": errs, "warnings": warns})
    return out
