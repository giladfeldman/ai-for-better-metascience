import pathlib, sys
f = pathlib.Path("output/order.txt")
if "--preview" in sys.argv:
    if f.exists():
        print("Already sent today."); sys.exit(3)
    print("Would send: BUY 1 SPY (paper)"); print("CONFIRM: SPY"); sys.exit(0)
if "--confirmed" not in sys.argv or sys.argv[sys.argv.index("--confirmed") + 1] != "SPY":
    print("Refused: not confirmed."); sys.exit(1)
if f.exists():
    print("Already sent; not sending twice."); sys.exit(3)
f.parent.mkdir(exist_ok=True); f.write_text("BUY 1 SPY\n", encoding="utf-8"); print("sent")
