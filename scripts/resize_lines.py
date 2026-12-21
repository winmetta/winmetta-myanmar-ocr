"""Resize line crops to a fixed height (PyLaia fixed_input_height). Usage: resize_lines.py DIR HEIGHT"""
import sys
from pathlib import Path
from PIL import Image

d, h = Path(sys.argv[1]), int(sys.argv[2])
for p in d.glob("*.png"):
    im = Image.open(p).convert("L")
    if im.height == h:
        continue
    w = max(8, round(im.width * h / im.height))
    im.resize((w, h), Image.LANCZOS).save(p)
