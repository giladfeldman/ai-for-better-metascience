# Testing and evidence

## Order
1. `python -m pytest -q tests` in the skill (engine and scripts; ~3 minutes).
2. The kit's own unit tests (vetted scripts against a simulated service: idempotency, dates, refusals).
3. `build_release.py` → `test_release.py` on the built zip (Windows, LOCAL-OS + STUB rows).
4. Bash stand-in: `test_release.py` under Git Bash (`bash START-CODESPACE.sh`), label STAND-IN and name the bash version
   (Git Bash is bash 5; a Mac has 3.2).
5. Container stand-in: the course devcontainer image (`mcr.microsoft.com/devcontainers/base:ubuntu-24.04` plus
   the setup script of the course when feasible) in Docker with `CODESPACES=true`; label STAND-IN with the
   image digest. Remove the containers and images afterwards.
6. Real services once: each external call the kit makes, once, with a test account (paper only),
   labelled LOCAL-OS with the service name in "How we know".
7. A real AI pass: every AI step through the guide in autopilot with one free model, a second model tried on one
   step. Record time and requests.
8. NOT RUN rows for every platform not reached: real Mac, real Codespace, tablet, class network.

## Scenario files (`tests/scenarios/*.json`)
Each names its answers in order, the expected status per step, files that must or must not exist, and text
that must or must not be printed. Every kit needs at least: an autopilot happy path, a `limit-*` path (stub AI
refuses everything) that still completes through the fallbacks, a protected-file tamper, a refused
confirmation that sends nothing, a deferred daily step, a hand-in with a planted key that is blocked, and a
resume after quitting.

## Rules
- Each new check is watched failing once (plant the error, see it fail, remove it).
- A scenario that passed on a different zip hash is history, not evidence for this release.
- Sandboxes are fresh: new work folder, new home when the scenario says `fresh_home`, ordinary path (not Temp).
- Never put a stand-in result in a real-device cell. Never write "works on Mac" from a Git Bash run.

## Simulated learners (public hackathons)
A new AI session gets **only** the unpacked release zip and one sentence: "Do this hackathon." It must not see this skill, the private
folder or the answers' location. Four roles, each a separate session:
1. **Literal beginner:** does exactly what is written, clicks nothing that is not mentioned, knows no term that is not explained.
2. **Makes mistakes:** wrong file, skips a step, starts twice, stops halfway and comes back.
3. **Without AI:** the free AI stops at the second step and never returns.
4. **Teacher:** prepares a class from `TEACH.md`, with two made-up students of whom one hands in nothing, and resets it afterwards.

Each writes down every place where it guessed, searched or gave up. **Every guess is a defect**, also when the guess was right. Do it once with
a strong model and once with a free model that learners really get: a strong model reads past gaps. Label: SIMULATED-LEARNER. This finds
missing and broken steps. It cannot show confusion, boredom or learning, and the README never calls it a person.

## Awkward computers
A user name with spaces, and one with non-English letters; a synchronised desktop; no administrator rights; no Python, R or Git; a cut
connection; a full disk; a blocked download; started from inside the zip. The kit passes when its message says what to do next.

## Switches for tests
`HACKATHON_NO_BROWSER=1` opens nothing. `HACKATHON_SHARE=off` asks and sends nothing. `HACKATHON_FREE_AI_CACHE=<file>` keeps a newer list of free models
out of the person's own folder: the start file looks for one on GitHub each time, which needs no yes because nothing about the learner is sent.

## Real machines for public repositories
GitHub's free Windows and Mac machines, started by hand. On the Mac the unpacked folder is marked as downloaded from the internet, as a browser does. R, pandoc and
Quarto that those machines bring along are hidden first. Started with `gh workflow run real-computers.yml`; no AI is used there. Their Windows is a server edition: say so. What no machine can show (security pop-ups as a
person sees them, screen readers) is written as NOT RUN.

## TEST-RESULTS.md shape
Header: kit version, zip SHA-256, engine version, date. Then one table:
| scenario / check | platform | label | result | time | zip |
and a "Not run" list with the reason and who could run it.

## Pilot (optional)
When someone who is not the author can try it before class: they start from the e-mail and the guide only. Do not help for five minutes.
Every hesitation becomes a fix. Most hackathons have no pilot; then this row is NOT RUN, and the simulated learners do not replace it.

## Smoke (day −1 and class morning, 10 minutes, on the class network)
`smoke.py`: reach every external service the kit uses, one tiny request per free model (time it), and the kit's
own check command. Decision rule printed at the end: GO / USE PLAN C for <step>.
