---
name: course-qa
description: Test the course home and the shared builder. Runs all checks and tests and says plainly what was not tested.
---
# Test
1. `python tools/course.py`: the list, the texts, the links, private details.
2. `python tools/course.py --online`: every address in the texts and every key page in the list of free models answers, and every hackathon marked available has a page with a download.
3. In `.claude/skills/hackathon-builder`: `python -m pytest -q tests`. It takes some minutes. A skipped test is not a passed one: say why it was skipped.
4. Something shared changed? Make a throwaway hackathon with `scripts/new_public_repo.py` and look at it as a learner.
5. Report: passed, failed (with the last lines), not run (why). Do not repair in this skill.
