# Engine contract (engine 1.0)

## Source layout of a hackathon
```
NN-Hackathon-K-<name>/
  hackathon.json            build config (below)
  PLAN.md  FEASIBILITY.md  TEST-RESULTS.md  AUDIT.md  AUDIT-manual.json
  README.md                 start here: what it is, which file is for whom, timeline
  STUDENT-WALKTHROUGH.md  AI-BACKUP.md  EMAIL-TO-STUDENTS.md   -> .docx beside each + dist/student/
  INSTRUCTOR-RUN-SHEET.md   minute plan, answers               -> .docx beside it + dist/instructor/
  guide-images/             real screenshots and charts from a recorded run (used by the walkthrough)
  kit/<Template>/           the student's work folder as first installed
    guide/kit.json  guide/steps.json  guide/prompts/*
    AGENTS.md  ...the hackathon's own scripts and data
  kit/lib/                  optional extra helpers copied into the zip's lib/
  tests/scenarios/*.json    kit scenarios for test_release.py
  tests/results/*.json      written by test_release.py
  smoke.py                  class-network smoke check
  dist/                     built: <zip_folder>.zip, RELEASE.json, student/, instructor/
  archive/                  superseded builds
```

## hackathon.json
```json
{"id": "my-kit", "title": "My hackathon", "version": "1.0.0",
 "template": "kit/MyKit", "zip_folder": "MyKit",
 "work_dir": {"default": "~/MyKit", "codespace": "/workspaces/MetaScience/MyKit"},
 "kit_owned": ["guide/*", "analysis/common.py"],
 "exclude": ["data/signal_log.csv"],
 "modules": ["M-ACCOUNT", "M-DAILY"],
 "student_docs": ["STUDENT-WALKTHROUGH.md", "AI-BACKUP.md", "EMAIL-TO-STUDENTS.md"],
 "instructor_docs": ["INSTRUCTOR-RUN-SHEET.md"]}
```
`docs` overrides where the audit looks (defaults: the top-level names above).
Optional (engine 1.0.5): `zip_extra` [files copied to the zip root, e.g. the class .pptx],
`zip_docs` [.md files whose .docx goes to the zip root], `zip_answers` [.md files shipped as .md and .docx under
`zip_answers_dir`, default `answers/`]. The build refuses (exit 1, "NOT BUILT (docs for the zip)") if a shipped
.md/.txt/.json holds an e-mail address, a key or a home-folder path.
`kit_owned` files are replaced on update (old copy kept in `backups/update-<time>/`); everything else in the
template is copied only when missing, so student work is never overwritten.

## guide/kit.json
`title`, `models` (free models, best first), `opencode_args` (extra `opencode run` flags, e.g. `--auto`; prove what they allow before shipping), `protected` (files restored if the AI changes them), `protected_generated` (files the kit's setup writes, such as the AI's settings file; the setup also writes `guide/pristine/<file>`, and the guide checks them once that copy exists),
`handin` {`name`, `include` [globs], `exclude` [globs], `secret_patterns` [regex], `max_mb`, `team_from` [file, key]: where the team name for the hand-in file name is read (default `["prereg/strategy.json", "team"]`; engine 1.0.2)}. The hand-in step scans every included file, whatever its size, after blanking embedded `data:...;base64,...` pictures and fonts (a self-contained HTML report is full of key-like runs); a hit names the file, the line and the first 4 characters (engine 1.0.1, LESSONS L14).
The build adds `id` and `version` and copies each protected file to `guide/pristine/`.

## guide/steps.json — one object per step, in order
| field | meaning |
|---|---|
| `id`, `title`, `kind` | kind: `info` / `run` / `ai` / `confirm` / `handin` |
| `cmd` | argv for `run` and `confirm`; `{python}` = the guide's Python, `{uv}` = uv (PATH, then ~/.local/bin, ~/.cargo/bin). A `confirm` cmd runs attached to the terminal, so it can refuse when no person is typing |
| `verify` | argv of the automatic check; exit 0 passes, 10 = not yet (deferred), else fails |
| `preview` | `confirm` only: prints what would happen and a line `CONFIRM: <word>` |
| `requires` | ids that must have passed first; a daily step requiring a daily step needs it on the same date |
| `blocks_rest` | default true: an unmet `requires` stops the guide here |
| `daily` + `instance` | repeat per date; `instance` argv prints the date key (from the service's clock) |
| `optional` | a failure does not stop the guide; not counted as required |
| `interactive` | `run` with the terminal attached (key wizard) |
| `timeout` | seconds (default 900) |

Prompts: `<id>.txt` (the prompt), `.why.txt` (why it is written this way / what the step does), `.check.txt`
(what you should see), `.fallback.txt` (how to do it without the AI), `.error.txt` (the fix prompt),
`.info.txt` (text of an info step). The lint requires .txt/.why/.check/.fallback for every ai step and .why for
every run and confirm step.

## Exit codes a step script uses
0 = done · 3 = nothing to do (passes; e.g. no order today) · 10 = not possible yet (deferred, offered again next
start; e.g. the market has not closed) · anything else = failed.

## State (`<work>/state/guide-state.json`)
`steps[<id>]` or `steps[<id>@<date>]` = {status: passed | failed | skipped | deferred | blocked | waived, at,
mode, seconds, route ("no-ai")}. `log/guide-log.md` is written by the guide (not the AI). A snapshot zip of the
student's files is saved after every passed step (`state/snapshots/`, last 30); `--undo` restores one.

## Start and update (`lib/start.py`)
Refuses to run from inside a zip preview; verifies every kit file's SHA-256 (catches half-unzipped folders and
cloud placeholders); installs or updates the work folder; then runs `guide/guide.py` with the same arguments
(`--autopilot`, `--status`, `--step ID`, `--undo`, `--version`). `--setup-only` installs without the guide.
Work folder: `GUIDE_WORK_DIR` (tests) > Codespace (`CODESPACES=true`: `work_dir.codespace`) > `work_dir.default`.

## Test hooks
`GUIDE_ANSWERS` (file of scripted answers), `GUIDE_OPENCODE` (`python|stub_opencode.py`), `GUIDE_NO_CLIPBOARD`,
`GUIDE_SILENT_SEC` (default 480), `GUIDE_MAX_SEC` (default 1500), `NO_COLOR`.
