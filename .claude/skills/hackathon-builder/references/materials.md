# Student and instructor materials

The bar: a lost first-year student, holding only the guide, finishes every step without asking. Passing the audit is necessary, not enough
(LESSONS L16). This page is for a kit on the shared engine that is run in a class; a public hackathon has `LEARN.md` and `TEACH.md` instead
(`references/public-repository.md`).

## Where the files go (top level of the hackathon folder)
| File | For | Notes |
|---|---|---|
| `README.md` | teacher | start here: what it is, which file is for whom, timeline, rebuild commands |
| `STUDENT-WALKTHROUGH.md` (+ .docx) | students | C11; the main document |
| `AI-BACKUP.md` (+ .docx) | students | when the free AI stops |
| `EMAIL-TO-STUDENTS.md` (+ .docx) | teacher → students | C13 |
| `INSTRUCTOR-RUN-SHEET.md` (+ .docx) | teacher | C12, C17; includes the answers |
| `guide-images/` | walkthrough | real screenshots and charts from a recorded run |

The build writes each `.docx` next to its `.md` and into `dist/student/` or `dist/instructor/`. Never edit a
.docx. Superseded documents go to `archive/<version>_<date>_<reason>/`.

## Writing rules (all documents)
- Plain words; explain each technical term once, the first time, and keep a "Words you will see" table.
- Every instruction is something to *do*, in order, followed by **what you should see**.
- Prompts go in `>` blocks, word for word as in `guide/prompts/<step>.txt` (they become copy boxes in Word).
- Commands: Windows in PowerShell syntax, Mac/Codespace in bash; label each.
- One paragraph per source line (no hard wraps inside a paragraph: Word turns each line into a paragraph).

## How to write the walkthrough — R3 (audited as C11, then read by a fresh reader)
1. **Record a full practice run first** on the exact zip (`test_release.py`, or by hand), keeping every
   screen's text and the output files. Everything below is copied from that run, never imagined.
2. Write in this order (skeleton: `templates/STUDENT-WALKTHROUGH.md`):
   - **Today's question** and the meta-science lesson in plain words.
   - **What your team will have at the end** (the files), **how you are graded**, **what counts as done**.
   - **The rules**; **how today works** (the two windows, every guide key, how to paste per platform).
   - **Words you will see**; **Your files** (kit folder vs work folder, how to open each file type, how to open
     a terminal in the work folder, how to repeat or undo a step).
   - **Before class, at home**: start blocks for Windows, Mac and Codespace, each setup step with its real
     output and its "if unsure, choose X"; the setup proof (a screenshot of READY).
   - **One section per step** (heading names the step id): what happens, the full prompt for AI steps, **what you
     should see** (real output), a **NUMBER CHECK** where the code makes numbers, a picture where the student
     must look at something, **Check it yourself**, and **Without the AI (N)** with exact by-hand actions.
   - Checkpoints with a **Behind?** time cut; **Hand in**; **If something goes wrong** (symptom → action).
3. **Fresh-reader check (C22)**: give a reader with no build context (a Sonnet subagent told to act as a lost
   first-year student, then a human pilot) only the student documents. They list every point where they would
   stop, guess or ask. Fix each one or list it in the run sheet. Record the count and the fixes in
   `AUDIT-manual.json` C22. One of our drafts passed the audit and still had 18 such points.

## Email — C13
Outcome in student words; length, teams, no coding needed, $0, marks not for profit; the setup at home with the
three downloads (kit zip, walkthrough, AI-BACKUP); setup-proof deadline; accounts and the route without one;
what to bring (laptop, or the Codespace for tablets, Chromebooks and failed installs); data and privacy.

## AI-BACKUP
What students see when the AI stops (exact messages); then in order: stop, wait one minute, switch model (M),
do the step without the AI (N), call the teacher after 10 minutes. Which steps never need the AI. Keys only in
the guide's key step.

## Run sheet — C12, C17
File table · day −7..0 checklist (email, pilot, smoke day −1 and morning) · minute plan with checkpoints · time
cuts · Plan C and its rule (stuck > 10 min) · **answers**: every NUMBER CHECK value and the discussion point ·
grading rubric · Not tested (by name) · troubleshooting (symptom, cause, fix) · after class (harvest timings
and stuck points).
