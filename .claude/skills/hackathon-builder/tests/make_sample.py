"""python tests/make_sample.py <new empty folder>   writes the sample hackathon there"""
import sys
from pathlib import Path
from public_sample import make
print(make(Path(sys.argv[1]).resolve()))
