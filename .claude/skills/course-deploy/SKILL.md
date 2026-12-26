---
name: course-deploy
description: Publish a new state of the course home, and bring changes of the shared parts to the hackathons. Publishes only after the maintainer said yes.
---
# Publish
Publishing cannot be fully undone. Do steps 1 to 3, show the result, and wait for a clear yes from the maintainer.
1. The review, qa and cleanup skills are done. `TODO.md` has no serious problem.
2. `python tools/course.py --online` passes.
3. Show what changes, for whom, and what was not tested. For the list of free models: every kit in use reads it, so show the old and the new list.
4. After the yes: add a line to `CHANGELOG.md`, commit, push.
5. Something shared changed? In each hackathon: `python scripts/new_public_repo.py <its folder> --update`, then its own qa and deploy skills. One release each.
6. Open the page on the web and follow it as a learner for three clicks.
