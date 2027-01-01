# The hackathon standard

## Contents
<!-- md-toc: generated from this file's headings; edit the headings, not this list -->
- L. Learning: what makes it a lesson and not a demo
- R. Two routes, one kit
- K. The kit
- H. Honest evidence
- P. Rights, privacy and care
- S. Slides
- G. The public repository
- Words that a check looks for
- Changing this standard

Version 2, 2026-12-26. It applies to every hackathon of the course, new and old. A hackathon passes by **what a learner can
do with it**, not by which files exist. Each item has an id, so that a test, a lesson or an issue can point to it.

**How each item is checked**
- **check**: `tools/check.py` in the hackathon's own repository fails when it is not met. No AI and no account needed.
- **audit**: `scripts/audit.py` of this skill (kits on the shared engine).
- **read**: a person or an AI reads and judges, and writes the evidence in `TEST-RESULTS.md`. "PARTIAL" and "NOT RUN" are honest
  answers; an empty cell is not.

An item that cannot be met needs a written reason in `TODO.md`, in words a stranger understands.

## L. Learning: what makes it a lesson and not a demo

| id | Standard | Check |
|---|---|---|
| L1 | **One lesson in one sentence**, about how science goes wrong or right, not about a tool. It stands at the top of the README and comes back in the last slide. | check (present), read (is it one lesson?) |
| L2 | **3 to 5 objectives a teacher could observe** ("finds a planted error and shows the line"), never "understands" or "is aware of". Every activity and every check names the objective it serves; an activity that serves none goes. | check (count, verbs, links) |
| L3 | **Prior knowledge is stated** and a two-minute way to get it is given. No coding is assumed unless the README says so. | check (present) |
| L4 | **Learners commit before they see.** Before each result, they write their own answer. The kit shows that first answer beside the result. | read |
| L5 | **A check for understanding in every part**, with the usual wrong answer and what it means. The answer stands at the end of the guide, never next to the question. | check (per part), read |
| L6 | **By hand first, then with the AI.** The learner does a small piece alone, so there is something to compare the AI with. Where doing it by hand would be a second course, they inspect a finished result instead. | read |
| L7 | **Reflection on the AI:** what did it get wrong, and how did you know? "It looked wrong" is not a check; opening the source, the data or the code is. | check (present), read |
| L8 | **A finish line and an exit after each part.** One paper, one effect or one simulation is a complete result. Nothing forces completing everything. The learner can stop and continue another day. | check (finish line per part) |
| L9 | **Room for their own ideas:** a choice of topics with an own-idea option, extensions in several directions, and a working starting point that is worth extending. | check (present), read |
| L10 | **Two short matched transfer tasks** on new material, one before and one after, without help, each with a key and scoring guide. They give the learner feedback; they do not show that the hackathon works. Error-finding tasks include correct cases, and false alarms are scored. | check (both exist, keys differ), read (matched?) |
| L11 | **Nobody waits for a machine.** While the AI or a computation runs, the guide gives something useful to do. | read |
| L12 | **Visible work.** Learners see and edit the request to the AI, see what it did, and can read commented code. A script that does everything unseen teaches nothing. | read |
| L13 | **Difficulty fits:** a beginner finishes the minimum in the stated time, and someone fast has a next step. Real, varied material; no invented "expert mode". | read (simulated learners, `references/testing.md`) |

## R. Two routes, one kit

| id | Standard | Check |
|---|---|---|
| R1 | **Alone** (`LEARN.md`) and **in class** (`TEACH.md`) are both complete. Neither says "ask your teacher" or "as we saw last week" without an alternative. | check (class-only words), read |
| R2 | An activity that needs other people has a **real solo equivalent**, named as what it is. A set of analyses made by our own code is a specification curve, not "other analysts". | read |
| R3 | `LEARN.md`: the outcome first; then one section per step with the exact request, **what you should see** (from a recorded run), a number to compare, and the way to do it without the AI; at the end, "If something goes wrong". A lost beginner holding only this file finishes. | check (per step), read (fresh reader) |
| R4 | `TEACH.md`: preparation list, minute plan with checkpoints and time cuts, what to do when the AI or the network fails, the answers, assessment with a scoring guide, how to shorten and adapt, and five short questions after class. | check (parts present) |
| R5 | **Nothing is held back.** Slides, answers and keys ship with the kit. The guide says when opening them early would spoil the exercise, and leaves the choice to the learner. | check (answers in the zip) |
| R6 | Every document a learner must open is also there as Word or a web page: many students cannot open `.md`. | check |

## K. The kit

| id | Standard | Check |
|---|---|---|
| K1 | **Learners act through the AI or by a double-click**, never by typing in a terminal. The same start file name on Windows and Mac. The kit looks for the tools it needs itself and says, for each missing one, what the AI should do about it. | check (terminal words in learner documents) |
| K2 | **Every step works without the AI**, without a card and without a terminal. Tested once per route by cutting the AI off halfway. | check (route per step), read (test result) |
| K3 | **The code decides, the AI explains.** Each result comes from a script in the kit. Moving from an AI answer to code that gives the same result every time is part of the lesson. | audit C5, read |
| K4 | **The AI is a lab partner.** Its instructions make it fix problems, help skip or change a step after one sentence on what that changes, and suggest what next. No "refuse" or "stop". Safety sits in code and in honest labels. What an AI must not see in a step is not in the folder where it works. | check (blocking words), read (probe with a real AI) |
| K5 | **Another free AI in a minute**, also when the AI is silent: a card with the signs and the clicks. The kit fixes no single model. All model names come from `free-ai.json`. | check (every model name is on the list), read |
| K6 | **True status.** Steps are passed, failed, skipped, deferred or done without AI, and are reported as such. "All done" only when it is. | audit C6 |
| K7 | **Anything that acts on the world** (an order, a submission, publishing) runs in a checked script that shows first what will happen and then asks once. The AI holds no tool that can do it. | audit C8, read |
| K8 | **Confirmation is a decision, not a ritual.** A step shows what it found and offers a choice. It never asks people to type that they have done something. | check (known phrases), read |
| K9 | **Updates keep the learner's work.** Kit files are replaced with a backup; the learner's files are never overwritten. | audit (scenario `update`) |
| K10 | **Keys** are asked for by a small helper, kept outside the kit, never printed. Learners use their own free accounts. Hand-ins are built from a list of allowed files and scanned. | audit C9, C10 |
| K11 | **Awkward computers:** a user name with spaces or non-English letters, a synchronised desktop, no administrator rights, no Python, R or Git, a cut connection, a full disk, started from inside the zip. The message says what to do next. | read (test result per case) |
| K12 | **Costs nothing**, for learners and teachers. The guide says at each sign-up: never enter a card. | check (warning present) |

## H. Honest evidence

| id | Standard | Check |
|---|---|---|
| H1 | **The tested zip is the shipped zip.** `TEST-RESULTS.md` names its SHA-256. A rebuild is a new release. | check |
| H2 | **Each result says how it was obtained**, with the labels below. A stand-in never fills the cell of a real machine; a simulated learner is never called a person; NOT RUN is written out. | check (labels), read |
| H3 | **Every check has been seen failing** on a planted error. | check (its own self-test), read |
| H4 | **Numbers come from code.** Each number in a slide or guide can be traced to a script and the exact data that ships. Uncertainty is shown, and the text says what the result does not show. Numeric answer keys are confirmed with a second method. Example data drawn by chance are close to the average of many draws. | read |
| H5 | **Numbers used as an example are invented**, never taken from an answer key. | read |
| H6 | **Problems are for review.** We say what does not match and show the evidence. We never suggest fraud. Real papers are named only when that is needed and fair; own or made-up material is better. | check (words), read |
| H7 | **Known problems are public** in `TODO.md`, in plain words, with who is affected and a way around. No serious one is open at a release. | check |

| Label | Means | Counts as the real thing? |
|---|---|---|
| STUB | with a stand-in for the AI or a service | no |
| STAND-IN | another system playing the part (a container for a Codespace, Git Bash for a Mac) | no |
| LOCAL-OS | the real start file on the builder's own computer | that system only |
| REAL-OS | a real, fresh Windows or Mac machine, or a real Codespace | yes |
| REAL-AI | a real free model did the step | yes, for that model and date |
| SIMULATED-LEARNER | an AI played a learner with only the public files | no; finds missing steps, not confusion |
| CLASS | used in a class; say which version | yes |

## P. Rights, privacy and care

| id | Standard | Check |
|---|---|---|
| P1 | `THIRD-PARTY.md` has a row for every dataset, picture, scale, article, font and piece of code we did not make: source, licence, and why we may share it. An unclear row blocks the release. Otherwise the learner downloads the item, or we make our own. | check (every data and picture file has a row) |
| P2 | **Nothing personal or private:** no names, addresses, paths, class links, student work, private projects. Checked in documents, slides, notes, picture descriptions, file properties, nested zips and commit records. | check (patterns), private leak scan (also commit records and names) |
| P3 | Articles are pointed to by DOI, never included, unless their licence allows it. | check (no PDF without a row) |
| P4 | **What leaves the computer is said and asked.** Statistics and reports only after a yes with nothing pre-selected (`share/`). The guide says what the AI service receives, and warns against pasting unpublished work or personal data. | check (`PRIVACY.md` is the generated one) |
| P5 | **Accessible:** contrast, text size, picture descriptions, captions, plain language, never colour alone. | check (slides), read (pages) |
| P6 | Exercises are training, not research on the learners. | read |

## S. Slides
S1: every deck is built with the shared slide system and follows `references/slides.md`. It is rebuilt from text, never cleaned up
from an old deck. **check** (`check_deck.py`), then every slide is looked at as a picture.

## G. The public repository

| id | Standard | Check |
|---|---|---|
| G1 | The layout in `references/public-repository.md`, made with `scripts/new_public_repo.py`. | check |
| G2 | Five skills that a stranger can use: review, qa, cleanup, deploy, demo. They call only files in the repository. All real checks are in `tools/check.py`, so nobody needs an AI to contribute. | check |
| G3 | AGPL-3.0 for everything we made, a link to scirenity.com, and in plain words: a site or tool that you build from the kit and publish must share its source too. | check |
| G4 | Every web address is on the repository's list of allowed addresses, and answers. | check |
| G5 | The README shows the video (1 to 2 minutes, captions), made only when the hackathon has passed everything else. | check (when listed) |

## Words that a check looks for
Learner documents and AI instructions are searched for the phrases in `public/tools/words.json`: terminal instructions, blocking
words, class-only words, ritual confirmations, accusations. A hit is a question, not a verdict: a line can be allowed in
`tools/check.json` with a reason that a reader can judge.

## Changing this standard
A new item needs a real incident or a learner's need, and a way to check it. Merge before adding. When an item changes, every
repository gets it through `scripts/new_public_repo.py --update`, and its check is watched failing once.
