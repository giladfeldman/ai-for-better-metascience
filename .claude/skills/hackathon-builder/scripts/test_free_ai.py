"""Try every free model of the list on one real step in OpenCode, and note which ones did it. Only those are offered to learners.

    python scripts/test_free_ai.py            try the models that have no result yet
    python scripts/test_free_ai.py --all      try all of them again (after a new OpenCode or a new list)
    python scripts/test_free_ai.py MODEL ...  only these

It uses the maintainer's own OpenCode sign-ins, one short request per model. A model of a service without a sign-in is written as not
tried, never as passed. A model under "too_slow" did this small step once, but gave nothing within five minutes when it had to review a
whole plan; it is tried again only with --all or by name. The step: read a file, write one line about it into another file, and change nothing else.
"""
import datetime as dt
import json
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "free-ai"), str(ROOT / "templates")]
import free_ai  # noqa: E402
from smoke import opencode_exe  # noqa: E402

FILE = ROOT / "free-ai" / "free-ai.json"


def step(exe, model, seconds=150):
    """'' when the model did the step, else why not."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        d = Path(t)
        (d / "output").mkdir()
        (d / "notes").mkdir()
        (d / "output/made.txt").write_text("made: 4273 rows\n")
        import os
        try:
            p = subprocess.run([exe, "run", "--format", "json", "-m", model, "Read output/made.txt. Write one line that explains it into notes/answer.txt."], cwd=d,
                               env={**os.environ, "PWD": str(d)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds,
                               creationflags=0x08000000 if os.name == "nt" else 0)
        except subprocess.TimeoutExpired:
            return f"no result after {seconds} s"
        f = d / "notes/answer.txt"
        if f.is_file() and "4273" in f.read_text(encoding="utf-8", errors="replace").replace(",", ""):
            return "" if (d / "output/made.txt").read_text() == "made: 4273 rows\n" else "changed the source file"
        errors = [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{") and '"error"' in x[:200]]
        return "did not write the answer" + (": " + json.dumps(errors[0].get("error"))[:160] if errors else "")


def save(names, tested, version):
    """After every model, so that a stopped run keeps what it found."""
    d = json.loads(FILE.read_text(encoding="utf-8"))
    d["tested"] = {n: tested[n] for n in names if n in tested}
    d["updated"] = max([d["updated"], *d["tested"].values()])
    d["tested_with"] = "OpenCode " + version.split()[-1].lstrip("v")
    FILE.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return len(d["tested"])


def main(a):
    d = json.loads(FILE.read_text(encoding="utf-8"))
    exe, have = opencode_exe(), free_ai.connected()
    if not exe:
        raise SystemExit("OpenCode is not installed")
    version = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip()
    tested, only = dict(d.get("tested") or {}), [x for x in a if not x.startswith("--")]
    names = ["/".join(m) for m in free_ai.models({**d, "tested": None})]
    todo = [n for n in names if (n in only or not only and ("--all" in a or n not in tested and n not in d.get("too_slow", {}))) and n.partition("/")[0] in have]
    lock = threading.Lock()

    def service(models):                     # one at a time per service: a free service slows down or refuses several at once
        for n in models:
            why = step(exe, n)
            print(f"{'PASS' if not why else 'FAIL'} {n} {why}", flush=True)
            with lock:
                tested.pop(n, None)
                if not why:
                    tested[n] = dt.date.today().isoformat()
                save(names, tested, version)

    groups = {}
    for n in todo:
        groups.setdefault(n.partition("/")[0], []).append(n)
    with ThreadPoolExecutor(len(groups) or 1) as pool:
        list(pool.map(service, groups.values()))
    for n in names:
        if n.partition("/")[0] not in have:
            print(f"NOT TRIED {n}: no sign-in here")
    print(f"{save(names, tested, version)} of {len(names)} models may be offered (OpenCode {version})")


if __name__ == "__main__":
    main(sys.argv[1:])
