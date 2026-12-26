import pathlib, sys
f = {"made": "output/made.txt", "answer": "notes/answer.txt", "order": "output/order.txt"}[sys.argv[1]]
ok = pathlib.Path(f).exists() and pathlib.Path(f).read_text(encoding="utf-8").strip() != ""
print(("OK " if ok else "MISSING ") + f)
sys.exit(0 if ok else 1)
