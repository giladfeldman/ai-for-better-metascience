# The public repository of a hackathon

One hackathon is one repository, made with
`python scripts/new_public_repo.py <folder> --name many-analysts --title "Many analysts"`. The folder is new and has no history: private
repositories are never turned public, and files are copied from a written list, never "everything except".

## Layout
| Path | What it is | Written by |
|---|---|---|
| `README.md` | lesson in one sentence, video, what you do and get, start, what was tested | the hackathon |
| `LEARN.md` | the route alone, complete | the hackathon |
| `TEACH.md` | minute plan, what can go wrong, answers, scoring, how to shorten | the hackathon |
| `tasks/before.md`, `tasks/after.md`, `answers/` | the matched tasks (feedback for the learner, not proof that the lesson works) and every answer | the hackathon |
| `kit/` with `AGENTS.md` | what the learner works in | the hackathon |
| `slides/deck.yaml`, `slides/deck.pptx` | the deck as text, and the built deck | the hackathon |
| `TEST-RESULTS.md`, `TODO.md`, `CHANGELOG.md`, `THIRD-PARTY.md`, `CITATION.cff` | evidence, known problems, history, rights | the hackathon |
| `START-WINDOWS.cmd`, `START-MAC.command`, `start/start.py` | the double-click: asks about sharing once, looks at the computer, opens the guide; without Python it opens `LEARN.docx` | shared |
| `start/start.json` | what this hackathon needs: `check`, `open`, `run` | the hackathon |
| `*.docx` next to the texts | made by `tools/word_copies.py`, never edited | the hackathon |
| `PRIVACY.md` | made from `share/message.json`; never edited | `share/privacy.py` |
| `free-ai.json`, `free-ai/` | the free models | shared |
| `tools/`, `share/`, `slides/system/`, five skills in `.claude/skills/`, `.github/`, `CONTRIBUTING.md`, `LICENSE` | the same everywhere | shared |

**Shared files are changed here and nowhere else**, then brought to each repository with `new_public_repo.py <folder> --update`.
`tools/shared.json` holds their fingerprints, and `tools/check.py` fails when one was edited in a hackathon.

## From a class folder to a public repository
1. **List what goes.** Write the list of files, with a reason for each. Everything else stays private: class names, links, student work,
   messages, recordings, articles, planning and review notes.
2. **Rebuild instead of cleaning.** Slides are written again in `deck.yaml`. Word files come from the text files. Pictures are taken again in an
   empty profile. A cleaned old file keeps what it hides: notes, authors, cropped parts of pictures.
3. **Rights** (`THIRD-PARTY.md`), before anything is copied.
4. **Bring the lesson up to standard:** parts L, R and K of `STANDARDS.md`, in that order. A tidy repository around a weak lesson is a failure.
5. `git init`, `git add` (the zip takes only files that git knows; `git update-index --chmod=+x START-MAC.command`), then write the tests of the kit and list them in
   `tools/check.json` (see each one fail once), then `python share/privacy.py > PRIVACY.md`, `python tools/word_copies.py`,
   `python slides/system/build_deck.py slides/deck.yaml`, `python tools/build_zip.py`, and `python tools/check.py --tests`, then `--self-test` once, then the leak scan of the private side with its list of private names.
6. Read the repository as a stranger (`testing.md`, "Simulated learners").
7. The maintainer sees it and says yes. Then it goes public, marked "not tested on real machines yet, no release".
8. Real Windows and Mac runs with the exact release zip. Then the release, the course page entry and, last, the video.

## `tools/check.json`
`learner_docs` (searched for terminal and class-only words), `sites` (allowed web addresses), `tests` (commands that must pass; a skipped test
is a failure), `not_supported` (a system that is left out, with the reason), `video` (its address; the README must show it), `allow` (a hit that is fine, with a reason of at least four words that a reader can judge).
