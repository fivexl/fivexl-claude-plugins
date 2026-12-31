# Finding likelihood

How likely a review finding is to happen **in this repository**, and what that decides. `cross-review`, `wrap-up` and `pr` share these rules.

## The tags

Copy this list into every review brief. Each finding carries one tag and names its trigger: what has to happen for the problem to show.

- `certain`: every time this code runs.
- `likely`: in ordinary use.
- `plausible`: in ordinary use, under one condition the reviewer names, such as a mistyped setting or a dropped connection.
- `rare`: it needs something this repository does not have, or two or more unusual things at once, or the reviewer cannot name the trigger.

## Who tags

- **The reviewer's tag stands.** Disagree with a finding by recording it as `not a defect` with a reason, never by changing its tag.
- A reviewer that left a tag out is asked for it once. Still untagged, the finding counts as `plausible`.
- When reviewers tag the same finding differently, the more likely tag wins.
- **Comments from a review bot on a pull request** usually carry no tag. Only for those, the session tags them itself, with the definitions above.

## What happens to a `rare` finding

It is **dropped**: not fixed, not asked about, even when the fix is safe. It gets one line in the summary or report with its `file:line`, and where there is a review
record, a row with the disposition `dropped (rare)`.

**Exception: security.** A security finding means that someone gains access, data or execution they should not have. Every `rare` one goes to the operator, all of them in
**one question** after the other questions, one line each: the file and what an attacker gains. "Leave all" is a valid answer, and it is quoted as the waiver of each row.
Security findings with another tag are asked one at a time, like any other decision.

## Settled

A finding is **settled** when it is fixed, waived by the operator, not a defect, or dropped as rare. Anything else still blocks a merge.
