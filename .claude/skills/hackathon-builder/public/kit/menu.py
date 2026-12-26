"""The way without an AI and without a terminal: pick a number, write your guess, see the result. The start file opens it.

Change STEPS: (text in the menu, question to answer first, script in this folder with its arguments). Delete this file, and "run" in
start/start.json, if the hackathon does not need a menu.
"""
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
STEPS = [
    ("Part 1: {{STEP}}", "What do you expect?", ["{{SCRIPT}}.py"]),
]


def ask(q):
    try:
        return input(q + " ").strip()
    except (EOFError, KeyboardInterrupt):
        return "0"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    while True:
        print("\n{{TITLE}}: write a number, or 0 to stop.")
        for i, (text, _, _) in enumerate(STEPS, 1):
            print(f"  {i}  {text}")
        n = ask("Number:")
        if n == "0":
            return 0
        if not n.isdigit() or not 1 <= int(n) <= len(STEPS):
            print("Write a number from the list.")
            continue
        _, question, script = STEPS[int(n) - 1]
        guess = ask(f"Your guess first. {question}")
        if guess and guess != "0":
            with (KIT / "MY-NOTES.txt").open("a", encoding="utf-8") as f:
                f.write(f"\n{text}. My guess: {guess}\n")
        r = subprocess.run([sys.executable, str(KIT / script[0]), *script[1:]], cwd=KIT)
        print(f"Your guess was: {guess or '(none)'}" if r.returncode == 0 else "That did not work. The lines above say why; nothing of yours was changed.")


if __name__ == "__main__":
    sys.exit(main())
