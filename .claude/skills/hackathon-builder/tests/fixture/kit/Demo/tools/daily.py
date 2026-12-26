import os, pathlib, sys
if os.environ.get("DEMO_DEFER"):
    print("Too early today: the market has not closed."); sys.exit(10)
pathlib.Path("output").mkdir(exist_ok=True)
pathlib.Path("output/daily.txt").write_text("day\n", encoding="utf-8"); print("daily done")
