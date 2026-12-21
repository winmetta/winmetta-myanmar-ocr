"""Synthetic training lines for line-level recognizers such as PyLaia.

Text comes from Pali in Myanmar script (every tipitaka-xml book except the one used for the real Pali
test lines, so no test text leaks) and from Win Metta's Burmese prose. Each line is drawn in a random
one of the 12 fonts (Unicode, Zawgyi, Win Innwa), cropped to its ink, and half of them are made scan-like.
The label is always the Unicode text without spaces, whatever the font.

Output (all under data/pylaia/): img/<id>.png, syms.txt, train.txt, val.txt in PyLaia's table format.
"""

import random
import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

from . import corpus
from .fonts import FONTS
from .legacy import convert_batch
from .paths import CST_MYMR, DATA
from .render import LINE_PX, _draw, scanify

OUT = DATA / "pylaia"
SEED = 20261222
TEST_BOOKS = {"vin01m.mul.xml"}  # the real Pali test lines come from this book
ALLOWED = re.compile(r"^[\u1000-\u109f\u2018\u2019\u201c\u201d.,;:!?()\-'\"]+$")


def _lines(rng: random.Random, n: int) -> list[tuple[str, str]]:
    files = sorted(p for p in CST_MYMR.glob("*.xml") if p.name not in TEST_BOOKS)
    pali = []
    for f in rng.sample(files, min(90, len(files))):
        xml = f.read_bytes().decode("utf-16")
        xml = re.sub(r"<note>.*?</note>", " ", xml, flags=re.S)
        for m in re.finditer(r"<p\b[^>]*>(.*?)</p>", xml, flags=re.S):
            pali.append(corpus.clean(re.sub(r"<[^>]+>", " ", m.group(1))))
    prose = [t for _, t in corpus.prose_paragraphs()]

    def lines_from(paras: list[str]) -> list[str]:
        out = []
        for p in paras:
            if corpus.mostly_myanmar(p):
                out += corpus.chunk(p, 10, rng.choice((30, 45, 60)))
        return list(dict.fromkeys(out))  # unique, in order

    pl, pr = lines_from(pali), lines_from(prose)
    rng.shuffle(pl)
    rng.shuffle(pr)
    take_pr = min(len(pr), int(n * 0.3))
    chosen = [("prose", t) for t in pr[:take_pr]] + [("pali", t) for t in pl[: n - take_pr]]
    rng.shuffle(chosen)
    return chosen


def _label(text: str) -> str | None:
    text = unicodedata.normalize("NFC", re.sub(r"\s+", "", text))
    return text if text and ALLOWED.match(text) else None


def _tight(img: Image.Image, rng: random.Random) -> Image.Image:
    box = img.point(lambda v: 255 if v < 200 else 0).getbbox()
    if not box:
        return img
    m = rng.randint(5, 16)
    x0, y0, x1, y1 = box
    return img.crop((max(0, x0 - m), max(0, y0 - m), min(img.width, x1 + m), min(img.height, y1 + m)))


def build(n_train: int = 6000, n_val: int = 300) -> None:
    from playwright.sync_api import sync_playwright

    rng = random.Random(SEED)
    lines = [(g, lab) for g, t in _lines(rng, n_train + n_val) if (lab := _label(t))]
    lines = lines[: n_train + n_val]
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    texts = [t for _, t in lines]
    conv = {k: dict(zip(texts, convert_batch(texts, "unicode", k), strict=True)) for k in ("zawgyi", "win-innwa")}
    per_font: dict[str, list[tuple[int, str]]] = {f.id: [] for f in FONTS}
    for i, (_, t) in enumerate(lines):
        per_font[rng.choice(FONTS).id].append((i, t))
    labels: dict[int, str] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=1, viewport={"width": 1400, "height": 900})
        for font in FONTS:
            rows, meta = [], {}
            for i, t in per_font[font.id]:
                c = conv.get(font.kind, {}).get(t) if font.kind != "unicode" else {"text": t, "notes": []}
                if any(n["code"] == "unmapped" for n in c["notes"]):
                    continue
                rid = f"r{len(rows)}"
                rows.append((rid, c["text"], LINE_PX))
                meta[rid] = (i, t)
            for k in range(0, len(rows), 200):  # keep each HTML page small
                for rid, img in _draw(font, rows[k : k + 200], page).items():
                    i, t = meta[rid]
                    r2 = random.Random(f"{SEED}|{i}")
                    img = _tight(img, r2)
                    if r2.random() < 0.7:
                        img = scanify(img, r2)
                    img.save(OUT / "img" / f"l{i:05d}.png")
                    labels[i] = t
            print(f"{font.id}: {len(rows)} lines")
        browser.close()
    ids = sorted(labels)
    val_ids = set(ids[:n_val])
    syms = sorted({c for t in labels.values() for c in t})
    (OUT / "syms.txt").write_text("<ctc> 0\n" + "".join(f"{c} {i}\n" for i, c in enumerate(syms, 1)), encoding="utf-8")
    for name, keep in (("train", [i for i in ids if i not in val_ids]), ("val", [i for i in ids if i in val_ids])):
        (OUT / f"{name}.txt").write_text("".join(f"l{i:05d} {' '.join(labels[i])}\n" for i in keep), encoding="utf-8")
    print(f"{len(ids)} lines, {len(syms)} symbols, train {len(ids) - len(val_ids)}, val {len(val_ids)} -> {OUT}")


def real_test_table() -> Path:
    """Crops of the real test lines (Zawgyi poetry, scanned Pali) as a PyLaia table, plus an id list."""
    import json

    (OUT / "real").mkdir(parents=True, exist_ok=True)
    rows, ids = [], []
    for js in sorted((DATA / "real").glob("*.json")):
        meta = json.loads(js.read_text(encoding="utf-8"))
        if meta.get("font_kind") not in ("real-zawgyi", "real-scan-pali"):
            continue
        lab = _label(meta["truth_unicode"])
        if not lab:
            continue
        dst = OUT / "real" / f"{js.stem}.png"
        Image.open(js.with_suffix(".png")).convert("L").save(dst)
        rows.append(f"{js.stem}\t{meta['font_kind']}\t{lab}\n")
        ids.append(js.stem)
    (OUT / "real_truth.tsv").write_text("".join(rows), encoding="utf-8")
    (OUT / "real_ids.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
    print(f"{len(ids)} real test lines")
    return OUT / "real_truth.tsv"
