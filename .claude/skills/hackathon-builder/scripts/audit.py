"""Audit a hackathon folder against the core contract (STANDARDS.md) and write AUDIT.md next to it.

Usage:  python -I audit.py <hackathon folder>
Automatic items are checked here. Manual items (C7, C14, C17-done, C18, C19, C20) are read from
<folder>/AUDIT-manual.json: {"C7": "evidence ...", "C19": {"waive": "reason"}}. Exit 0 only when no item
FAILS and every manual item has evidence or a waiver (waivers are listed).
Document locations come from hackathon.json "docs" (defaults below).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import zipfile

SKILL = pathlib.Path(__file__).resolve().parents[1]
DOCS = {"plan": "PLAN.md", "feasibility": "FEASIBILITY.md", "tests": "TEST-RESULTS.md",
        "walkthrough": "STUDENT-WALKTHROUGH.md", "email": "EMAIL-TO-STUDENTS.md",
        "run_sheet": "INSTRUCTOR-RUN-SHEET.md", "smoke": "smoke.py"}
LAUNCHERS = ["START-WINDOWS.cmd", "AUTOPILOT-WINDOWS.cmd", "START-MAC.command", "AUTOPILOT-MAC.command",
             "START-CODESPACE.sh", "AUTOPILOT-CODESPACE.sh"]
MANUAL = {"C7": "Consequences go through code (confirm steps, AI has no acting tool)",
          "C14": "Every verify / NUMBER CHECK seen failing on a planted error",
          "C17": "Novice pilot done and smoke run on the class network (before class: plan only)",
          "C18": "$0 to students, no keys of ours, no always-on service",
          "C19": "Fair grading and an account-free route",
          "C20": "Open issues in TODO.md; superseded files archived",
          "C22": "A fresh reader (not the author) followed only the student documents; every stuck point fixed or listed",
          "C25": "One-minute switch to another free provider: card, switch-model skill, no pinned model, rehearsed for real"}


# This script keeps its own C ids (old audits name them); STANDARDS.md version 2 has these:
NEW_ID = {'C1': 'L1 L2',
          'C2': 'K12', 'C3': 'H1', 'C4': 'K1', 'C5': 'K2 K3', 'C6': 'K6', 'C7': 'K7', 'C8': 'K7', 'C9': 'K10',
          'C10': 'K10',
          'C11': 'R3 R6',
          'C12': 'R4',
          'C13': 'R4',
          'C14': 'H3',
          'C15': 'H2',
          'C16': 'H1',
          'C17': 'K11',
          'C18': 'K12',
          'C19': 'L7 R4', 'C20': 'H7', 'C21': 'H4', 'C22': 'R3 L13', 'C25': 'K5'}


def has_all(text: str, words: list[str]) -> list[str]:
    return [w for w in words if not re.search(w, text, re.I)]


def main(argv: list[str]) -> int:
    folder = pathlib.Path(argv[0]).resolve()
    cfg = json.loads((folder / "hackathon.json").read_text(encoding="utf-8"))
    docs = {**DOCS, **cfg.get("docs", {})}
    rows: list[tuple[str, str, str]] = []

    def row(cid: str, ok: bool | None, note: str) -> None:
        rows.append((cid, "PASS" if ok else ("N/A" if ok is None else "FAIL"), note))

    def read(key: str) -> str:
        f = folder / docs[key]
        return f.read_text(encoding="utf-8") if f.exists() else ""

    plan = read("plan")
    miss = has_all(plan, ["lesson", "audience", "minimum core", "time budget", "machine time", "modules", "decision"])
    row("C1", bool(plan) and not miss, "PLAN.md " + ("missing" if not plan else ("lacks: " + ", ".join(miss) if miss else "complete")))
    feas = read("feasibility")
    verdict = re.search(r"verdict\W+(GO|NO-GO)\b", feas, re.I)
    row("C2", bool(verdict) and verdict.group(1).upper() == "GO" and "$0" in feas,
        f"verdict {verdict.group(1) if verdict else 'missing'}; $0 {'stated' if '$0' in feas else 'not stated'}")

    lint = subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "build_release.py"), str(folder), "--lint"],
                          capture_output=True, text=True)
    dist = folder / cfg.get("dist", "dist")
    rel = json.loads((dist / "RELEASE.json").read_text(encoding="utf-8")) if (dist / "RELEASE.json").exists() else {}
    zpath = dist / rel.get("zip", "-")
    names: list[str] = []
    same_engine = False
    if zpath.exists():
        with zipfile.ZipFile(zpath) as z:
            names = [n.split("/", 1)[1] for n in z.namelist() if "/" in n]
            top = z.namelist()[0].split("/")[0]
            g = next((n for n in z.namelist() if n.endswith("/guide/guide.py")), None)
            same_engine = bool(g) and z.read(g) == (SKILL / "engine" / "guide.py").read_bytes()
    row("C3", lint.returncode == 0 and same_engine,
        ("lint OK" if lint.returncode == 0 else "lint FAILED: " + lint.stdout.strip()[-300:]) +
        ("; zip engine = skill engine" if same_engine else "; zip engine differs from skill engine (rebuild)"))
    missing_l = [n for n in LAUNCHERS if n not in names]
    row("C4", not missing_l, "all six launchers" if not missing_l else "missing " + ", ".join(missing_l))

    tpl = folder / cfg["template"]
    steps = json.loads((tpl / "guide" / "steps.json").read_text(encoding="utf-8"))
    kit = json.loads((tpl / "guide" / "kit.json").read_text(encoding="utf-8"))
    # Every scenario must have passed on the SHIPPED zip, in its latest run on each platform. Reading only the
    # latest results file let a one-scenario re-run (--only) stand for the whole suite.
    results = sorted((folder / "tests" / "results").glob("*.json"))
    expected = ["launcher", "inzip", "damaged", "update"] + sorted(
        json.loads(f.read_text(encoding="utf-8"))["name"] for f in (folder / "tests" / "scenarios").glob("*.json"))
    latest: dict[tuple[str, str], bool] = {}                       # (scenario, platform) -> passed in its latest run
    for f in results:
        run = json.loads(f.read_text(encoding="utf-8"))
        if run.get("zip_sha256") == rel.get("zip_sha256"):
            for r in run.get("results", []):
                latest[(r["name"], run.get("platform", "?"))] = r["ok"]
    platforms = sorted({p for _, p in latest})
    passed = {n for (n, _p), ok in latest.items() if ok} - {n for (n, _p), ok in latest.items() if not ok}
    missing = [n for n in expected if n not in passed]
    limit_ok = [n for n in passed if n.startswith("limit")]
    row("C5", bool(limit_ok), f"passing limit-* scenario(s) on the shipped zip: {', '.join(limit_ok) or 'none'}")
    row("C6", rel.get("engine", "0") >= "1.0", f"engine {rel.get('engine', 'not built')}")
    acting = [s["id"] for s in steps if s["kind"] == "confirm"]
    row("C8", bool(kit.get("protected")) if acting or "M-ACCOUNT" in cfg.get("modules", []) else None,
        f"protected: {', '.join(kit.get('protected', [])) or 'none'}")
    row("C9", lint.returncode == 0 and "contains a key" not in lint.stdout, "build secret scan clean" if lint.returncode == 0 else "see lint")
    has_handin = any(s["kind"] == "handin" for s in steps)
    row("C10", has_handin and bool(kit.get("handin", {}).get("include")), "handin step + allow-list" if has_handin else "no handin step")

    wt = read("walkthrough")
    wdocx = dist / "student" / (pathlib.Path(docs["walkthrough"]).stem + ".docx")
    miss = has_all(wt, ["windows", "mac", "codespace", "if something goes wrong", "proof|screenshot"])
    if re.search(r"^>", wt, re.M) is None:                            # a line-start match needs MULTILINE
        miss.append("a '>' prompt line")
    # What a student needs to follow it alone (a step table is not a walkthrough)
    if not re.search(r"what (you|your team) will have", wt, re.I):
        miss.append("'What you will have' (the outcome, first)")
    if not re.search(r"what counts as done", wt, re.I):
        miss.append("'What counts as done'")
    flat = " ".join(wt.split()).lower()
    ai_steps = [s for s in steps if s["kind"] == "ai"]
    for s in steps:
        if s["kind"] == "info":
            continue
        if not re.search(rf"^(#+|\s*[-*]\s+\*\*|\*\*)[^\n]*\b{re.escape(s['id'])}\b", wt, re.M):
            miss.append(f"a section for step {s['id']}")
    for s in ai_steps:
        pf = tpl / "guide" / "prompts" / f"{s['id']}.txt"
        head = " ".join(pf.read_text(encoding="utf-8").split())[:60].lower() if pf.exists() else ""
        if head and head not in flat:
            miss.append(f"the prompt of {s['id']} in full")
    if len(re.findall(r"without the ai", wt, re.I)) < len(ai_steps):
        miss.append(f"'Without the AI' for each of the {len(ai_steps)} AI steps")
    if len(re.findall(r"should see", wt, re.I)) < 3:
        miss.append("'what you should see' for the steps")
    if not re.search(r"number check", wt, re.I):
        miss.append("a NUMBER CHECK (numbers the screen must show)")
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", wt)
    if not [i for i in imgs if ((folder / docs["walkthrough"]).parent / i).exists()]:
        miss.append("an image of what the student sees")
    fresh = wdocx.exists() and (folder / docs["walkthrough"]).exists() and wdocx.stat().st_mtime >= (folder / docs["walkthrough"]).stat().st_mtime
    wt_ok = bool(wt) and not miss and fresh
    row("C11", wt_ok, ("walkthrough lacks: " + ", ".join(miss) + "; " if miss and wt else "") +
        ("Word copy up to date" if fresh else "Word copy missing or older than the .md"))
    rs = read("run_sheet")
    miss = has_all(rs, ["minute", "checkpoint", "time cut", "plan c", "not tested", "troubleshoot", "pilot", "smoke"])
    row("C12", bool(rs) and not [m for m in miss if m not in ("pilot", "smoke")], "run sheet " + ("lacks: " + ", ".join(miss) if miss else "complete") if rs else "run sheet missing")
    row("C13", bool(read("email")), "email present" if read("email") else "email missing")
    tr = read("tests")
    sha12 = rel.get("zip_sha256", "")[:12]
    labels = [l for l in ("STUB", "BASH32", "CONTAINER", "LOCAL-OS", "REAL-OS", "DEVICE", "PILOT-HUMAN", "CLASS") if l in tr]
    row("C15", bool(sha12) and sha12 in tr and bool(labels), f"names zip {sha12 if sha12 in tr else 'NOT the current zip'}; labels {', '.join(labels) or 'none'}")
    failed = sorted({f"{n} ({p})" for (n, p), ok in latest.items() if not ok})
    row("C16", not missing and not failed,
        f"{len(expected) - len(missing)}/{len(expected)} scenarios passed on the shipped zip ({', '.join(platforms) or 'no runs'})"
        + (f"; not passed: {', '.join(missing)}" if missing else "") + (f"; latest run failed: {', '.join(failed)}" if failed else ""))
    row("C17", "pilot" in rs.lower() and "smoke" in rs.lower() and (folder / docs["smoke"]).exists(),
        "pilot + smoke planned, smoke script present" if (folder / docs["smoke"]).exists() else "smoke script missing")
    consult = [d for d in folder.rglob("consult*") if d.is_dir() and any(d.glob("*.md"))]
    row("C21", bool(consult), f"round folder {consult[0].relative_to(folder) if consult else 'missing'}")

    man = json.loads((folder / "AUDIT-manual.json").read_text(encoding="utf-8")) if (folder / "AUDIT-manual.json").exists() else {}
    waivers = []
    for cid, what in MANUAL.items():
        v = man.get(cid)
        if isinstance(v, dict) and v.get("waive"):
            rows.append((cid, "WAIVED", f"{what}. Reason: {v['waive']}")); waivers.append(cid)
        elif v and re.match(r"\s*(PARTIAL|PLAN ONLY)\b", str(v)):
            # Evidence that says it is incomplete is shown as such, never as CONFIRMED.
            rows.append((cid, "PARTIAL", f"{what}. Evidence: {v}"))
        elif v:
            rows.append((cid, "CONFIRMED", f"{what}. Evidence: {v}"))
        else:
            rows.append((cid, "OPEN", f"{what}: no evidence recorded"))
    rows.sort(key=lambda r: int(r[0][1:]))
    bad = [r for r in rows if r[1] in ("FAIL", "OPEN")]
    partial = [r[0] for r in rows if r[1] == "PARTIAL"]
    out = [f"# Audit against the core contract — {cfg['title']} {cfg['version']}", "",
           f"Written by `hackathon-builder/scripts/audit.py` on {dt.datetime.now():%Y-%m-%d %H:%M}. "
           f"Zip {rel.get('zip', '-')} sha256 {sha12 or '-'}.", "",
           f"**Verdict: {'PASS' if not bad else 'FAIL'}** ({len(bad)} item(s) failing or open; {len(waivers)} waived; "
           f"{len(partial)} partial{': ' + ', '.join(partial) if partial else ''}).", "",
           "| id | result | standard | detail |", "|---|---|---|---|"]
    out += [f"| {c} | {s} | {NEW_ID[c]} | {n.replace('|', '/')} |" for c, s, n in rows]
    (folder / "AUDIT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[4:]))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
