# Phases in detail

## 0 Intake
Ask (or read from the message): the meta-science lesson, date and length, audience (programme,
prior skills), accounts students may need, what must be handed in, grading weight. Record decisions with dates
in PLAN.md. Look through the other hackathons of the course for reusable parts.

## 1 Plan (C1)
PLAN.md headings: Lesson · Audience · Format · Minimum core · Time budget (machine time / student time /
instructor time per step, with the AI-wait tail at the 90th percentile) · Modules (with reasons) · Grading ·
Decisions. A step whose machine-time tail exceeds its student time gets a cut or a precomputed fallback.

## 2 Feasibility (C2)
Call every external service live from this machine and record URL, status, time, fields used, free-tier
limits, and what happens with 40 students behind one IP. Search for an existing tool that does the job.
Verdict GO / NO-GO with the reason. Student cost must be $0.

## 3 Scaffold
`python -I scripts/new_hackathon.py <folder> --id <id> --title "<title>" --template <WorkFolderName>` copies
`templates/` into the folder. Fill in hackathon.json.

## 4 Content
Design steps so the **code decides**: each deliverable comes from a script the student runs (`run` step) with
an automatic `verify`. AI steps explain, critique, or draft text the student edits; their `verify` checks the
file exists and is filled. Every AI step: prompt, why, check, fallback, error prompt. Every acting step:
`confirm` with preview and typed word. List protected files. Write AGENTS.md: course rules (never invent; every
number from code; log AI use), task rules, API traps. Lint until clean.

## 5 Documents (C11-C13, C22) — see materials.md
Record a full practice run of the zip first; write every step from it (real output, numbers, pictures).
Then the fresh-reader check (C22): a reader with no build context follows only the student documents.
Done = audit C11 PASS **and** every stuck point fixed or listed. A passing audit alone is not done (L16).

## 6 Build
`build_release.py` — reproducible zip (fixed times, sorted, mode bits), Word copies, RELEASE.json with the
hash. Archive the previous dist first: `archive/<name>_before-<change>_<date>/`.

## 7 Test (C14-C16) — see testing.md

## 8 Review (C21)
Give the package and the kinds of failure to another AI model (no-AI path, idempotency, dates, truthful state,
platform start). Ask it to find other cases of each kind. Keep its answer.

## 9 Audit and report
`audit.py` → AUDIT.md. Fill AUDIT-manual.json with evidence for C7, C14, C17, C18, C19, C20 (or waivers with
reasons). Report: the result, what needs a decision, what could not be confirmed, what was checked and how, what is open.

## 10 Class
Day −7: email out. Day −7..−2: pilot. Day −1 and class morning: smoke. During class: checkpoints, Plan C rule.
After class: collect `log/guide-log.md` timings (not AI text) from hand-ins; add measured times to the run
sheet; candidate lessons wait until someone has judged them.
