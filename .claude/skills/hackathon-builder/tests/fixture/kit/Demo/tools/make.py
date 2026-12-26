import pathlib
pathlib.Path("output").mkdir(exist_ok=True)
pathlib.Path("output/made.txt").write_text("made\n", encoding="utf-8")
print("made output/made.txt")
