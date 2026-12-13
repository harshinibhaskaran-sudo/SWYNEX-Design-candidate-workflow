# Task 01 - Design Candidate Workflow (Full Stack Development Internship)

> All data is **synthetic practice data**. No real people, credentials or production systems are used.

**Deliverable:** workflow and schema that map candidate and recruiter states with transition permissions.

## Project structure
```
input/        practice-data.csv, data-dictionary.csv, mock-input.json   (originals, untouched)
schema/       record.schema.json          <- the SCHEMA (field rules)
workflow/     workflow.json               <- the WORKFLOW (states, transitions, permissions)
src/          workflow.py, validate.py, run_pipeline.py, run_tests.py
output/       working-output.csv, data-quality-report.txt
validation/   validation-template.csv (blank), validation-results.csv (filled), test-log.txt
docs/         state-diagram.png/.dot, permissions-matrix.md, CHANGES.md
```

## Setup (about 2 minutes)
1. Install Python 3.9+ (check with `python --version`). **No extra libraries are needed** (standard library only).
2. Open a terminal in the project folder.
3. Run:
   ```
   python src/run_pipeline.py    # original input -> output/working-output.csv
   python src/run_tests.py       # runs 11 validation cases -> validation/validation-results.csv
   ```
   (Optional diagram: `dot -Tpng docs/state-diagram.dot -o docs/state-diagram.png` needs Graphviz.)

## Original -> output workflow
`input/practice-data.csv` -> read as text -> validate each row against `schema/record.schema.json`
-> attach only actions/states permitted to the roles assigned to that record by `workflow/workflow.json`
-> `output/working-output.csv` + `data-quality-report.txt`

## The workflow
![diagram](docs/state-diagram.png)

States (from the `status` column): **open**, **pending**, **closed**.

| Action | From -> To | Who may do it |
|---|---|---|
| start_review | open -> pending | recruiter |
| request_info | pending -> open | recruiter |
| close_decision | pending -> closed | recruiter |
| withdraw | open/pending -> closed | owner, agent |
| reopen | closed -> open | recruiter |

`requester` and `viewer` are read-only. A transition is allowed only if **(1)** the action exists from the current state,
**(2)** the actor's role is permitted, and **(3)** the actor is the party actually on that record
(`role` for candidate side, `reviewer_role` for recruiter side). Full table: `docs/permissions-matrix.md`.

## Schema (summary)
| Field | Rule | Severity |
|---|---|---|
| application_id | text, `APPLICATION-####` | error |
| role | owner / agent / requester | error |
| status | open / pending / closed | error |
| submitted_date | ISO date/time | warning |
| reviewer_role | recruiter / viewer | error |

Missing or empty values are always errors and are never filled in.

## Findings on the practice data (24 records)
- 0 hard errors.
- `submitted_date` holds placeholders ("Submitted Date 1-5"), but the data dictionary says ISO date/time. All 24 flagged as warnings and left unchanged.
- 9 of 24 records have `reviewer_role = viewer`, so no recruiter is assigned and review actions are blocked on them.
- Status counts: open 9, pending 10, closed 5. `mock-input.json` matches the CSV exactly.

## Validation evidence
`validation/validation-results.csv` (expected / observed / pass_fail / evidence) and `validation/test-log.txt`.
Observed values come from running the code, and PASS is computed automatically. 12 cases cover a normal case (T01), an empty input (T02),
a constraint violation (T03), invalid transitions, wrong party, missing field, unknown status, full-file run, JSON/CSV consistency,
and permission-aware action visibility (T12).

## Assumptions
1. The dataset has only 3 statuses, so the workflow uses those 3 rather than inventing extra stages.
2. `role` = candidate-side party; `reviewer_role` = recruiter-side party.
3. Permission rules (who can do which action) are my design decisions. The input data does not define them.
4. `requester` and `viewer` have no transition rights.

## Limitations
- Simulated logic only: no database, login, or real user authentication.
- `submitted_date` cannot be validated as a real date because the practice file has placeholders.
- Transitions are checked one at a time; there is no history/audit log yet (a good next step).
- The output's `allowed_actions` is the union of actions available to the candidate-side role and reviewer-side role recorded on that application; it does not represent a logged-in user's identity or replace authentication.
