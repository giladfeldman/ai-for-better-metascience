---
name: course-cleanup
description: Tidy the course home. Brings the list, the texts and the shared parts back in line and keeps the open problems honest.
---
# Tidy up
1. `courses.json` first: is every status true today? Then `python tools/course.py --write` puts the list into `README.md`.
2. Read `README.md` and `TEACHING.md` as a stranger. Remove what is said twice. Correct what is no longer so.
3. `TODO.md`: close what is solved, and check that it is. Words a stranger understands; who notices it, and what helps meanwhile.
4. In the builder: at most 15 active lessons in `LESSONS.md`. A lesson that every hackathon must follow moves to `STANDARDS.md`.
5. The list of free models: `scripts/test_free_ai.py` tries each one. A model that does not do one real step leaves the list.
6. `python tools/course.py`.
