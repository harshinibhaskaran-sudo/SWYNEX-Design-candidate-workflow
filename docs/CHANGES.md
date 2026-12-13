# Explanation of changes (original -> output)

The original input `input/practice-data.csv` is **never modified** (a hash check in test T10 proves it).
`output/working-output.csv` keeps the 5 original columns exactly as they were and appends 5 columns:

| New column | Meaning |
|---|---|
| valid | yes/no: passed schema checks |
| allowed_actions | actions available from the current status to the candidate-side and reviewer-side roles assigned to that record |
| next_states | states reachable through those assigned parties' permitted transitions |
| recruiter_assigned | yes if reviewer_role = recruiter |
| data_quality_flags | problems found (never silently fixed) |

Values NOT changed: `submitted_date` (placeholders like "Submitted Date 1" are flagged, not replaced).

## Final review updates

- `allowed_actions` and `next_states` are now permission-aware: they include only transitions available to the roles actually assigned to each application. Read-only `requester`/`viewer` records do not show transition actions unless another assigned party is permitted to perform one.
- The data-quality report now records a repository-relative input path (`input/practice-data.csv`) instead of a machine-specific absolute path.
- Added T12 to verify permission-aware actions and reachable states.
