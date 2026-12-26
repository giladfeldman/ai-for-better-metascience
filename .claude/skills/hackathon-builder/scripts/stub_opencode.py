"""A stand-in for `opencode run --format json` used by the tests (label STUB in TEST-RESULTS).

STUB_MODE   ok (default) | limit | error | silent | crash | noevents
STUB_SCRIPT optional python file run as `python STUB_SCRIPT "<prompt>"` in the work folder in ok mode,
            to imitate the AI doing the work (e.g. filling a plan or running a step's script).
STUB_LOG    optional file that gets one line per call (model + first 60 characters of the prompt).
The JSON event shapes copy what OpenCode 1.x prints: {"type": "...", "part": {...}} and {"type": "error", "error": {...}}.
"""
import json
import os
import subprocess
import sys
import time


def emit(ev: dict) -> None:
    print(json.dumps(ev), flush=True)


def main() -> int:
    args = sys.argv[1:]
    model = args[args.index("-m") + 1] if "-m" in args else "?"
    prompt = args[-1] if args else ""
    if os.environ.get("STUB_LOG"):
        with open(os.environ["STUB_LOG"], "a", encoding="utf-8") as f:
            f.write(f"{model}\t{prompt[:60]!r}\n")
    mode = os.environ.get("STUB_MODE", "ok")
    per_model = os.environ.get("STUB_MODE_" + model.replace("/", "_").replace("-", "_").replace(".", "_"))
    mode = per_model or mode
    # Real OpenCode works in $PWD when it is set, not in the real current folder (probed 2026-11-18). The tests set
    # PWD to the download folder, as Mac Terminal does; a guide that does not pass the work folder fails here.
    pwd = os.environ.get("PWD")
    if pwd and os.path.realpath(pwd).lower() != os.path.realpath(os.getcwd()).lower():
        emit({"type": "error", "error": {"name": "StubFolderMismatch",
                                         "data": {"message": f"PWD={pwd} is not the folder the AI was started in ({os.getcwd()})"}}})
        return 1
    emit({"type": "step_start", "part": {"type": "step-start"}})
    if mode == "limit":
        emit({"type": "error", "error": {"name": "APIError", "data": {"message": "Free usage limit reached. 429 Too Many Requests"}}})
        return 1
    if mode == "error":
        emit({"type": "error", "error": {"name": "ProviderError", "data": {"message": "model not found"}}})
        return 1
    if mode == "crash":
        print("Segmentation fault", file=sys.stderr)
        return 139
    if mode == "noevents":
        return 0
    if mode == "silent":
        time.sleep(3600)
        return 0
    emit({"type": "text", "part": {"type": "text", "text": "I will do that. This answer mentions an API key and 'unauthorized' on purpose: words in the answer are not errors."}})
    if os.environ.get("STUB_SCRIPT"):
        emit({"type": "tool_use", "part": {"type": "tool", "tool": "bash"}})
        r = subprocess.run([sys.executable, os.environ["STUB_SCRIPT"], prompt], capture_output=True, text=True)
        emit({"type": "text", "part": {"type": "text", "text": (r.stdout + r.stderr)[-300:]}})
    emit({"type": "step_finish", "part": {"type": "step-finish"}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
