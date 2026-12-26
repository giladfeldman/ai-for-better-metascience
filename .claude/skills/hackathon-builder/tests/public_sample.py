"""A small finished hackathon, made with the real scripts: the example that the checker is tested on."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FILL = {
    "SCRIPT": "compare", "TITLE": "Two answers",
    "LESSON": "The same data can give different answers, because analysts make different reasonable choices.", "TIME": "45 min", "LEVEL": "Beginner",
    "PRIOR": "You can read a percentage. No coding and no statistics are needed.", "OUTCOME": "a one-page note with your guess, your result and one check of the AI",
    "PART": "One choice, two answers", "FINISH": "your note shows two results and says which question each one answers.", "GUESS": "write one number and how sure you are.",
    "STEP": "Run both analyses", "REQUEST": "Run kit/compare.py and show me both numbers.", "RESULT": "two lines, the first with 10 and the second with 4.",
    "BYHAND": "double-click START-WINDOWS.cmd; it prints the same two lines.", "QUESTION": "Is one of the two numbers wrong?", "WRONG": "yes, the first",
    "WHY": "both are right answers to different questions", "EXTENSIONS": "Change one choice in the script, or bring a small table of your own.", "PROBLEM": "Nothing happens after a double-click",
    "FIX": "Unpack the zip first, then start the file in the new folder", "ACTIVITY": "Guess, then run both analyses", "CHECKPOINT": "Everyone has a number written down", "CUT": "Skip the discussion in pairs",
    "ANSWERS": "The two results are 10 and 4.", "RUBRIC": "Two points for the note, two for the check.", "CHANGES": "With 20 minutes, do steps 1.1 and 1.2 only.",
    "TASK_BEFORE": "Two teams measured the same ten shops. Team A says prices rose by 6 percent, team B says 2 percent. Write down two reasons why both could be right, and one thing you would open to find out.",
    "TASK_AFTER": "Two groups counted the same eight schools. Group A reports 30 absent pupils, group B reports 18. Write down two reasons why both could be right, and one thing you would open to find out.",
    "KEY_BEFORE": "2 points for two reasons (which shops, which months), one for naming the data or the code.", "KEY_AFTER": "2 points for two reasons (which days, what counts as absent), one for naming the data or the code.",
}
OBJECTIVES = ["writes down a prediction before seeing a result", "runs two analyses of one table and says which question each answers", "names one error of the AI and shows what they opened to find it"]
DECK = '''title: Two answers
slides:
  - kind: opening
    title: One table, two answers?
    subtitle: A small example hackathon
    notes: Welcome everyone. Ask who thinks that two careful people always get the same result from one table. Learning alone, write it down.
  - kind: predict
    time: 1 min
    title: What will the table say?
    body:
      - big: {value: "____", size: 88}
      - text: Write your number now.
    notes: One minute of silence. Everyone writes a number before anyone runs anything. Learning alone, write it in your notes file.
  - kind: reflect
    title: Where was the AI wrong?
    body:
      - pairs: [[Name one, error it made], [Say how, you found out]]
    foot: "Free to use, change and share (AGPL-3.0)  ·  scirenity.com"
    notes: Two minutes alone, then compare with a neighbour or with the answers folder. Ask what they opened to find out.
'''


def run(*a, **k):
    return subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace", **k)


def make(root):
    r = run(SKILL / "scripts/new_public_repo.py", root, "--name", "two-answers", "--title", "Two answers")
    assert r.returncode == 0, r.stdout + r.stderr
    for f in [*root.rglob("*.md"), root / "kit/menu.py"]:
        t = f.read_text(encoding="utf-8")
        for o in OBJECTIVES:
            t = t.replace("{{OBJECTIVE}}", o, 1)
        t = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: FILL.get(m.group(1), m.group(0)), t)
        f.write_text(t, encoding="utf-8", newline="\n")
    (root / "kit/compare.py").write_text("print(10)\nprint(4)\n", newline="\n")
    (root / "kit/test_compare.py").write_text("import subprocess, sys, pathlib\nout = subprocess.run([sys.executable, pathlib.Path(__file__).with_name('compare.py')], capture_output=True, text=True).stdout.split()\nassert out == ['10', '4'], out\n", newline="\n")
    (root / "start/start.json").write_text(json.dumps({"check": ["{python}", "kit/compare.py"], "open": ["LEARN.docx"], "run": []}, indent=1) + "\n", newline="\n")
    (root / "slides/deck.yaml").write_text(DECK, encoding="utf-8", newline="\n")
    p = run(root / "tools/word_copies.py")
    assert p.returncode == 0, p.stdout + p.stderr
    cfg = root / "tools/check.json"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace('"tests": []', '"tests": [{"name": "compare", "cmd": ["{python}", "kit/test_compare.py"], "timeout": 60}]')
                   .replace('"github.com"]', '"github.com", "githubusercontent.com", "gnu.org", "fsf.org"]'), encoding="utf-8", newline="\n")
    p = run(root / "share/privacy.py")
    (root / "PRIVACY.md").write_text(p.stdout, encoding="utf-8", newline="\n")
    p = run(root / "slides/system/build_deck.py", root / "slides/deck.yaml")
    assert p.returncode == 0, p.stdout + p.stderr
    t = root / "TEST-RESULTS.md"
    t.write_text(t.read_text(encoding="utf-8").replace("| Mac | NOT RUN", "| Mac | STUB, STAND-IN"), encoding="utf-8", newline="\n")
    p = run(root / "tools/build_zip.py")
    assert p.returncode == 0, p.stdout + p.stderr
    sha = p.stdout.split("SHA-256: ")[1].strip()
    t.write_text(t.read_text(encoding="utf-8").replace("{{SHA}}", sha), encoding="utf-8", newline="\n")
    assert sha == hashlib.sha256((root / "dist/two-answers.zip").read_bytes()).hexdigest()
    return root
