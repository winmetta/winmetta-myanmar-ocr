"""Real pages from PDFs in data/real-src/<name>/book.pdf (git-ignored; downloaded by hand).

Two kinds of source, because truth is the hard part:

- `text-zawgyi`: a born-digital PDF whose text layer is Zawgyi (e.g. made in Word). Each text line is
  cropped from a rendered page and paired with the text layer converted to Unicode. Truth is automatic,
  so it is only as good as the converter and the PDF; it is labelled `real-zawgyi`. These are real fonts
  and real typesetting, but clean (no scanner noise).
- `scan`: page images with no usable text layer. Pages are rendered to data/real/NAME.png and a draft
  NAME.draft.txt is written with the best model's output. A draft is NOT truth: a person corrects it and
  saves it as NAME.txt (Unicode). Only reviewed NAME.txt pages enter the benchmark, so unreviewed drafts
  can never produce flattering numbers.
"""

import json
import random
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from . import models
from .legacy import convert_batch
from .paths import DATA, REAL_DIR
from .run import _ocr

SRC_DIR = DATA / "real-src"
DPI = 200
SEED = 20261221
MYANMAR = re.compile(r"[\u1000-\u109f]")

# name -> how to use data/real-src/<name>/book.pdf
BOOKS: dict[str, dict] = {
    "poetry-ngwe-taye": {"mode": "text-zawgyi", "pages": 12, "span": (5, 270)},
    "pali-parajika": {"mode": "scan", "pages": 3, "span": (20, 400)},
    "nissaya-parajika": {"mode": "scan", "pages": 3, "span": (20, 380)},
    "prose-kachin-towns": {"mode": "scan", "pages": 3, "span": (3, 36)},
}


def _render(pdf: Path, page: int, out_prefix: Path) -> Path:
    subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "-singlefile", "-f", str(page), "-l", str(page), str(pdf), str(out_prefix)], check=True)
    return out_prefix.with_suffix(".png")


def _text_lines(pdf: Path, page: int) -> list[tuple[str, tuple[float, float, float, float]]]:
    """(zawgyi text, (x0, y0, x1, y1) in PDF points) per text line, from poppler's layout analysis."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(page), "-l", str(page), str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    xml = re.sub(r"<!DOCTYPE[^>]*>", "", xml)
    root = ET.fromstring(xml)
    ns = {"x": "http://www.w3.org/1999/xhtml"}
    out = []
    for line in root.iterfind(".//x:line", ns):
        words = [w.text or "" for w in line.iterfind("x:word", ns)]
        box = tuple(float(line.attrib[k]) for k in ("xMin", "yMin", "xMax", "yMax"))
        out.append((" ".join(words), box))
    return out


def import_text_zawgyi(name: str, cfg: dict, rng: random.Random) -> int:
    pdf = SRC_DIR / name / "book.pdf"
    pages = sorted(rng.sample(range(cfg["span"][0], cfg["span"][1] + 1), cfg["pages"]))
    raw = []
    for p in pages:
        lines = [(t, b) for t, b in _text_lines(pdf, p) if len(MYANMAR.findall(t)) >= 6 and not re.search(r"[A-Za-z0-9@.]", t)]
        if not lines:
            continue
        png = _render(pdf, p, REAL_DIR / f".{name}-p{p:03d}")
        page_img = Image.open(png).convert("L")
        s = DPI / 72
        for i, (text, (x0, y0, x1, y1)) in enumerate(lines):
            pad = 8
            crop = page_img.crop((max(0, int(x0 * s) - pad), max(0, int(y0 * s) - pad), int(x1 * s) + pad, int(y1 * s) + pad))
            raw.append((f"{name}-p{p:03d}-l{i:02d}", text, crop))
        png.unlink()
    uni = convert_batch([t for _, t, _ in raw], "zawgyi", "unicode")
    n = 0
    for (stem, zaw, crop), u in zip(raw, uni, strict=True):
        if len(u["text"].replace(" ", "")) < 5:
            continue
        crop.save(REAL_DIR / f"{stem}.png")
        (REAL_DIR / f"{stem}.json").write_text(
            json.dumps({"psm": 7, "kind": "line", "font_kind": "real-zawgyi", "font": name, "truth_unicode": u["text"], "truth_legacy": zaw, "truth_source": "pdf text layer, Zawgyi to Unicode (automatic)"}, ensure_ascii=False),
            encoding="utf-8",
        )
        n += 1
    return n


def import_scan(name: str, cfg: dict, rng: random.Random) -> int:
    pdf = SRC_DIR / name / "book.pdf"
    best = next(m for m in models.all_models() if m.id == "best:mya")
    n = 0
    for p in sorted(rng.sample(range(cfg["span"][0], cfg["span"][1] + 1), cfg["pages"])):
        png = _render(pdf, p, REAL_DIR / f"{name}-p{p:03d}")
        draft = _ocr({"image_id": png.stem, "path": str(png.relative_to(DATA)), "psm": 6}, best)["output"]
        (REAL_DIR / f"{png.stem}.draft.txt").write_text(draft + "\n", encoding="utf-8")
        n += 1
    return n


def import_all() -> None:
    REAL_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    for name, cfg in BOOKS.items():
        if not (SRC_DIR / name / "book.pdf").exists():
            print(f"skip {name}: no data/real-src/{name}/book.pdf")
            continue
        n = import_text_zawgyi(name, cfg, rng) if cfg["mode"] == "text-zawgyi" else import_scan(name, cfg, rng)
        print(f"{name}: {n} {'line images' if cfg['mode'] == 'text-zawgyi' else 'page drafts'}")
    status()


def entries() -> list[dict]:
    """Manifest entries for the real material that has trustworthy truth."""
    out = []
    if not REAL_DIR.exists():
        return out
    for js in sorted(REAL_DIR.glob("*.json")):
        meta = json.loads(js.read_text(encoding="utf-8"))
        png = js.with_suffix(".png")
        out.append({"image_id": f"real__{png.stem}", "path": str(png.relative_to(DATA)), "item_id": png.stem, "genre": "real", "variant": "real", **meta})
    for txt in sorted(REAL_DIR.glob("*.txt")):
        if txt.name.endswith(".draft.txt"):
            continue  # unreviewed: not truth
        png = txt.with_suffix(".png")
        if png.exists():
            book = re.sub(r"-p\d+$", "", png.stem)
            out.append({"image_id": f"real__{png.stem}", "path": str(png.relative_to(DATA)), "item_id": png.stem, "kind": "paragraph", "genre": "real", "font": book,
                        "font_kind": "real-scan", "variant": "real", "psm": 6, "truth_unicode": txt.read_text(encoding="utf-8").strip(), "truth_legacy": ""})
    return out


def status() -> None:
    drafts = sorted(REAL_DIR.glob("*.draft.txt"))
    reviewed = [d for d in drafts if d.with_name(d.name.replace(".draft.txt", ".txt")).exists()]
    lines = len(list(REAL_DIR.glob("*.json")))
    print(f"real lines with automatic truth: {lines}; scan pages: {len(drafts)} drafted, {len(reviewed)} reviewed")
    for d in drafts:
        if d not in reviewed:
            print(f"  to review: correct data/real/{d.name} and save it as {d.name.replace('.draft.txt', '.txt')} (compare with {d.name.replace('.draft.txt', '.png')})")
