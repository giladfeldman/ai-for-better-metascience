# {{TITLE}}

**Start here.** <!-- What this hackathon is, in 3 lines, and which hackathon comes before/after it. -->

| File | For | What it is |
|---|---|---|
| `STUDENT-WALKTHROUGH.docx` | students | every step: what to do, what to paste, what you should see |
| `AI-BACKUP.docx` | students | what to do when the free AI stops |
| `EMAIL-TO-STUDENTS.docx` | you → students | send one week before class |
| `INSTRUCTOR-RUN-SHEET.docx` | you | minute plan, answers, troubleshooting |
| `dist/{{WORK}}-kit.zip` | students | the kit |

## Timeline

| Time | Part |
|---|---|

## Rebuild (PowerShell, from `.claude\skills\hackathon-builder` in the repo)

```powershell
python -I scripts\build_release.py "<this folder>"
python -I scripts\audit.py "<this folder>"
```
