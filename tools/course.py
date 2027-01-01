"""Check the course home, and put the list of hackathons into README.md. No AI, no account, nothing is sent anywhere.

    python tools/course.py              all quick checks
    python tools/course.py --write      make the table in README.md from courses.json
    python tools/course.py --online     and whether every web address answers, and every available hackathon has a download
    python tools/course.py --self-test  plants faults in a copy and sees that they are found
"""
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ".claude/skills/hackathon-builder"
FILES = ["README.md", "TEACHING.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md", "THIRD-PARTY.md", "TODO.md", "CHANGELOG.md", "CITATION.cff", "LICENSE",
         "courses.json", "tools/check.json", "free-ai.json", ".github/ISSUE_TEMPLATE/hackathon.yml", ".github/ISSUE_TEMPLATE/problem.yml", ".github/ISSUE_TEMPLATE/idea.yml",
         *(f".claude/skills/course-{k}/SKILL.md" for k in ("review", "qa", "cleanup", "deploy")),
         *(f"{BUILDER}/{f}" for f in ("SKILL.md", "STANDARDS.md", "LESSONS.md", "scripts/new_public_repo.py", "public/tools/check.py", "slides/template.pptx", "engine/guide.py"))]
SITES = {"scirenity.com", "orcid.org", "github.com", "raw.githubusercontent.com", "opencode.ai", "cran.r-project.org", "cloud.r-project.org", "doi.org", "docs.astral.sh", "astral.sh", "www.gnu.org"}
SAME = {"free-ai.json": "free-ai/free-ai.json", "LICENSE": "public/LICENSE", "SECURITY.md": "public/SECURITY.md", "CODE_OF_CONDUCT.md": "public/CODE_OF_CONDUCT.md"}
ELSEWHERE = ("TEACH.md", "LEARN.md", "PRIVACY.md", "TEST-RESULTS.md")       # files of each hackathon
STATUS = ("available", "preparing", "planned")
LINK = "https://github.com/giladfeldman/hackathon-"

IN_THE_BUILDER = ("STANDARDS.md",)                                         # named in the texts without its folder
FIELDS = ("id", "title", "lesson", "do", "level", "tool", "status", "wave")


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / BUILDER / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


check, free_ai = module("check", "public/tools/check.py"), module("free_ai", "free-ai/free_ai.py")


def table(hs):
    out = [] if any(h["status"] == "available" for h in hs) else ["**None of them can be downloaded yet.** A title becomes a link on the day its hackathon is ready.", ""]
    for wave, head in ((1, "### First group"), (2, "### Next")):
        out += [head, "", "| Hackathon | What it teaches | What you do | Level, programs, time | Status |", "|---|---|---|---|---|"]
        for h in (h for h in hs if h["wave"] == wave):
            name = f"[{h['title']}]({LINK}{h['id']})" if h["status"] == "available" else f"**{h['title']}**"
            time = f"; {h['hours']}{'' if 'minutes' in h['hours'] else ' hours'}" if h.get("hours") else ""
            titles = {x["id"]: x["title"] for x in hs}
            first = "; first do *" + "* and *".join(titles.get(b, b) for b in h["before"]) + "*" if h.get("before") else ""
            out.append(f"| {name} | {h['lesson']} | {h['do']} | {h['level']}; {h['tool']}{time}{first} | {h['status']} |")
        out.append("")
    return "\n".join(out)


def in_a_circle(start, before):
    seen, todo = set(), list(before.get(start, []))
    while todo:
        b = todo.pop()
        if b == start:
            return True
        if b not in seen:
            seen.add(b)
            todo += before.get(b, [])
    return False


def problems(root):
    r = check.Repo(root)
    read = r.read
    for f in FILES:
        if not (r.root / f).is_file():
            yield f"{f} is missing"
    try:
        hs = json.loads(read("courses.json"))["hackathons"]
    except (ValueError, KeyError):
        yield "courses.json cannot be read"
        return
    lacks = [f"courses.json: {h.get('id', h.get('title', 'an entry')) if isinstance(h, dict) else 'an entry'} has no '{k}'" for h in hs for k in FIELDS if not isinstance(h, dict) or h.get(k) in (None, "")]
    if lacks:
        yield from lacks                                   # the other checks need these fields
        return
    ids = [h["id"] for h in hs]
    if len(ids) != len(set(ids)) or not ids:
        yield "courses.json: no hackathons, or one is there twice"
    for h in hs:
        for k in ("title", "lesson", "do", "level", "tool"):
            if not str(h.get(k, "")).strip():
                yield f"courses.json: {h['id']} has no '{k}'"
        if h.get("status") not in STATUS:
            yield f"courses.json: {h['id']}: status is one of {', '.join(STATUS)}"
        if h.get("status") == "available" and not h.get("hours"):
            yield f"courses.json: {h['id']} is available, so it needs its measured hours"
        if h.get("status") == "preparing" and not h.get("class"):
            yield f"courses.json: {h['id']}: 'preparing' promises that it was used in a class"
        if h.get("status") == "planned" and h.get("class"):
            yield f"courses.json: {h['id']}: 'planned' says that it was never used in a class, but class is true"
        if h.get("wave") not in (1, 2):
            yield f"courses.json: {h['id']}: wave is 1 or 2; any other number would leave it out of the table"
        if in_a_circle(h["id"], {x["id"]: x.get("before", []) for x in hs}):
            yield f"courses.json: {h['id']} has to be done before itself"
        for b in h.get("before", []):
            if b not in ids:
                yield f"courses.json: {h['id']} builds on '{b}', which is not in the list"
    if table(hs) not in read("README.md"):
        yield "README.md does not show the list of courses.json: run python tools/course.py --write"
    for t in re.findall(r"^\| \d \| ([^|]+) \|", read("TEACHING.md"), re.M):
        if not any(h["title"] in t for h in hs):
            yield f"TEACHING.md plans '{t}', which is not in the list"
    for need in ("scirenity.com", "AGPL", "must share its source", "never enter a card"):
        if need not in read("README.md").replace("\n", " "):
            yield f"README.md lacks '{need}'"
    for f, src in SAME.items():
        if read(f) != read(f"{BUILDER}/{src}"):
            yield f"{f} differs from {BUILDER}/{src}: they must be the same"
    own = [f for f in r.text_files() if not f.startswith(BUILDER) and f != "tools/course.py"]
    for f in own:
        for u in check.URL.findall(read(f)):
            host = re.sub(r"^https?://([^/:?#]+).*", r"\1", u).lower().rstrip(".,")
            if host not in SITES and f != "free-ai.json":
                yield f"{f}: {host} is not on the list of allowed addresses in tools/course.py"
    for f in ("README.md", "TEACHING.md", "CONTRIBUTING.md", "TODO.md", "THIRD-PARTY.md", "CHANGELOG.md", "SECURITY.md"):
        for name in re.findall(r"`([\w./-]+\.(?:md|json|py))`", read(f)):
            if name not in ELSEWHERE and not (r.root / name).exists() and not (name in IN_THE_BUILDER and (r.root / BUILDER / name).exists()):
                yield f"{f} names `{name}`, which is not here"
    try:
        free = json.loads(read("free-ai.json"))
    except ValueError:
        free = {}
    for x in free_ai.problems(free):                       # the rules with which every kit reads this list
        yield f"free-ai.json: {x}"
    if free.get("tested") and free.get("updated", "") < max(free["tested"].values()):
        yield "free-ai.json: 'updated' is older than the newest test in it"
    numbers = {f: (re.search(pattern, read(f), re.M) or [0, "none"])[1] for f, pattern in
               (("tools/check.json", r'"version": "([\d.]+)"'), ("CITATION.cff", r'^version: "?([\d.]+)'), ("CHANGELOG.md", r"^## ([\d.]+)"))}
    if len(set(numbers.values())) > 1:
        yield "different version numbers: " + ", ".join(f"{f} {n}" for f, n in numbers.items())
    for f in r.files:
        if re.search(r"~/\.claude/skills|_shared/", read(f)) and f != "tools/course.py" and Path(f).suffix in (".md", ".py") and not f.endswith(("public/tools/check.py", "tests/test_public.py")):
            yield f"{f} uses something outside this repository"
        if f.startswith(f"{BUILDER}/tests/") or f in ("tools/course.py", f"{BUILDER}/public/tools/check.py", "LICENSE"):
            continue                                       # planted examples live in the tests
        for name, text in check.texts_in(f, (r.root / f).read_bytes()):
            for what, pat in check.PRIVATE:
                m = pat.search(text)
                if m:
                    yield f"{name}: {what} ('{m.group(0)[:12]}...')"
    for name in ("known-problems", "syntax"):
        yield from check.CHECKS[name][0](r)


def online(root):
    r = check.Repo(root)
    for h in json.loads(r.read("courses.json"))["hackathons"]:
        if h["status"] == "available":
            u = f"https://api.github.com/repos/giladfeldman/hackathon-{h['id']}/releases/latest"
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "link check"}), timeout=20) as a:
                    if not any(x["name"].endswith(".zip") for x in json.load(a)["assets"]):
                        yield f"{h['id']} is called available, but its release has no zip"
            except Exception as e:
                yield f"{h['id']} is called available, but it has no release ({getattr(e, 'code', type(e).__name__)})"
    seen = {u.rstrip(".,;:*)") for f in r.text_files() if not f.startswith(BUILDER) and f not in ("tools/course.py", "free-ai.json") for u in check.URL.findall(r.read(f))}
    seen |= {p["key_page"] if "key_page" in p else "https://missing.invalid" for p in json.loads(r.read("free-ai.json"))["providers"]}
    for u in sorted(seen):
        try:
            urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (link check)"}), timeout=20).close()
        except Exception as e:
            if getattr(e, "code", None) not in (401, 403, 405, 429):
                yield f"{u} does not answer ({getattr(e, 'code', type(e).__name__)})"


def edit(f, a, b):
    def go(root):
        p = root / f
        t = p.read_text(encoding="utf-8")
        assert a in t, (f, a)
        p.write_text(t.replace(a, b, 1), encoding="utf-8")
    return go


FAULTS = {
    "two version numbers": edit("CITATION.cff", "\nversion: 1.", "\nversion: 9."),
    "an entry without a field": edit("courses.json", '"lesson":', '"lessen":'),
    "a service without a free model": edit("free-ai.json", '"free_models": [', '"free_models": [], "was": ['),
    "a missing file": lambda root: (root / "TEACHING.md").unlink(),
    "a status that is not true": edit("courses.json", '"status": "planned", "class": false', '"status": "preparing", "class": false'),
    "a third group":  edit("courses.json", '"wave": 2', '"wave": 3'),
    "a circle": edit("courses.json", '"before": ["error-checking"]', '"before": ["verify-a-meta-analysis"]'),
    "planned but used": edit("courses.json", '"status": "planned", "class": false', '"status": "planned", "class": true'),
    "a file that is not here": edit("README.md", "`TEACHING.md`", "`TEACHING-GONE.md`"),
    "a list with an old date": edit("free-ai.json", '"updated": "20', '"updated": "19'),
    "an old table": edit("courses.json", "Many analysts", "Very many analysts"),
    "an unknown earlier hackathon": edit("courses.json", '["error-checking"]', '["gone"]'),
    "a plan with an unknown hackathon": edit("TEACHING.md", "| Build a simulation |", "| Build a rocket |"),
    "a private address": edit("README.md", "Made by", "Mail jane.placeholder@uni-place.edu. Made by"),
    "a home folder in the builder": edit(f"{BUILDER}/SKILL.md", "# hackathon-builder", "# hackathon-builder\nC:/Users/janep/x"),
    "a private skill in the builder": edit(f"{BUILDER}/SKILL.md", "# hackathon-builder", "# hackathon-builder\nRead ~/.claude/skills/x"),
    "an unknown web address": edit("README.md", "https://scirenity.com", "https://scirenity.com and https://not-ours.example.net"),
    "two different model lists": edit("free-ai.json", '"version": ', '"version": 1'),
    "an open serious problem": edit("TODO.md", "None known.", "- The list is empty."),
}


def self_test():
    before, missed = set(problems(ROOT)), 0
    for name, plant in FAULTS.items():
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "copy"
            shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns(*check.SKIP_DIRS))
            plant(d)
            ok = bool(set(problems(d)) - before)
        missed += not ok
        print("found " if ok else "MISSED", name)
    return missed


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--write" in a:
        p = ROOT / "README.md"
        t = p.read_text(encoding="utf-8")
        new = table(json.loads((ROOT / "courses.json").read_text(encoding="utf-8"))["hackathons"])
        p.write_text(re.sub(r"(<!-- made from courses.json[^\n]*\n).*?(<!-- end -->)", lambda m: m.group(1) + "\n" + new + "\n" + m.group(2), t, flags=re.S), encoding="utf-8", newline="\n")
        print("README.md shows the list of courses.json")
    if "--self-test" in a:
        return bool(self_test())
    bad = list(dict.fromkeys([*problems(ROOT), *(online(ROOT) if "--online" in a else [])]))
    for x in bad:
        print("  -", check.hide(x))
    print(f"\n{len(bad)} thing(s) to fix." if bad else "\nEverything is there and fits together." + ("" if "--online" in a else " Web addresses were not tried (--online).") + " The tests of the builder are separate: see the qa skill.")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
