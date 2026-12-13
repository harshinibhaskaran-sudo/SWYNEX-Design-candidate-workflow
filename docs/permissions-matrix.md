# Transition permissions matrix

| Action | From -> To | recruiter | owner | agent | requester | viewer |
|---|---|:-:|:-:|:-:|:-:|:-:|
| start_review   | open -> pending   | YES | no | no | no | no |
| request_info   | pending -> open   | YES | no | no | no | no |
| close_decision | pending -> closed | YES | no | no | no | no |
| withdraw       | open -> closed    | no | YES | YES | no | no |
| withdraw       | pending -> closed | no | YES | YES | no | no |
| reopen         | closed -> open    | YES | no | no | no | no |

Extra rule: the actor must be the party recorded on that application
(`role` for owner/agent/requester, `reviewer_role` for recruiter/viewer).
Records with `reviewer_role = viewer` have no recruiter, so review actions are blocked on them.
