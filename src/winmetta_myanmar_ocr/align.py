"""Get automatic truth for scanned Pali pages by aligning the model's draft reading with the Chattha
Sangayana text (tipitaka-xml, Myanmar script).

Steps, per page: OCR with best:mya (psm 6) to get text lines and their boxes; find where the page sits in
the CST book (fuzzy match of each line); align the page's lines with that stretch of CST text (character
edit alignment); give each line the CST characters aligned to it. The OCR text only locates the page; the
truth text is CST text, cut at syllable boundaries.

Limits, stated plainly:
- The printed edition and CST differ in spelling and punctuation in places, so some truth lines differ from
  the page. Lines whose truth is under 70% similar to the draft are dropped as misaligned, which favours
  lines `best:mya` read well, so scores on these lines are a little optimistic for that model.
- Printed paragraph numbers, headers, page numbers and footnotes are not in the text, so lines with
  them are left out. Only body lines are kept.
- Punctuation differs between the print and CST (the print has fewer commas, CST uses `!` where the print has
  the section mark) and line edges can be off by a few characters, so read the punctuation-ignored table for these
  lines and treat the absolute level as rough; the ranking between models is the useful part.
- Scores on these lines are automatic-truth scores (font kind `real-scan-pali`), not hand-checked ones.
"""

import csv
import io
import json
import re
import subprocess

from PIL import Image
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from . import models
from .paths import CST_MYMR, DATA, REAL_DIR, TESSERACT

# page images in data/real/ -> the CST file holding that book
BOOKS = {"pali-parajika": "vin01m.mul.xml"}
STANDALONE_NUMBER = re.compile(r"(?<![\u1000-\u1049])[\u1040-\u1049]+[\u104b.]?(?![\u1000-\u1049])")
CONSONANTS = set(chr(c) for c in range(0x1000, 0x1022)) | set(chr(c) for c in range(0x1023, 0x102B))
MIN_SIMILARITY = 0.7


def cst_book(filename: str, directory=None) -> str:
    xml = ((directory or CST_MYMR) / filename).read_bytes().decode("utf-16")
    xml = re.sub(r"<note>.*?</note>", " ", xml, flags=re.S)
    paras = [re.sub(r"<[^>]+>", " ", m) for m in re.findall(r"<p\b[^>]*>(.*?)</p>", xml, flags=re.S)]
    return re.sub(r"\s+", " ", " ".join(paras)).strip()


def ocr_lines(png, tessdata_dir, ) -> list[dict]:
    """Text lines with pixel boxes, from tesseract's TSV output."""
    proc = subprocess.run([TESSERACT, str(png), "stdout", "--tessdata-dir", str(tessdata_dir), "-l", "mya", "--psm", "6", "-c", "tessedit_create_tsv=1"],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    lines: dict[tuple, dict] = {}
    for row in csv.DictReader(io.StringIO(proc.stdout), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] != "5" or not row["text"].strip():
            continue
        key = (row["block_num"], row["par_num"], row["line_num"])
        x0, y0, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        ln = lines.setdefault(key, {"words": [], "box": [x0, y0, x0 + w, y0 + h]})
        ln["words"].append(row["text"])
        b = ln["box"]
        b[:] = [min(b[0], x0), min(b[1], y0), max(b[2], x0 + w), max(b[3], y0 + h)]
    return [{"text": " ".join(v["words"]), "box": v["box"]} for v in lines.values()]


def _syllable_start(text: str, i: int) -> int:
    """Move i back to the start of the syllable it falls in."""
    while 0 < i < len(text) and not (
        text[i] in CONSONANTS and text[i - 1] != "\u1039" and text[i + 1 : i + 2] not in ("\u1039", "\u103a")
    ):
        i -= 1
    return i


def align_page(stem: str, cst: str, compact: str, index: list[int], tessdata_dir, png=None, lines=None) -> list[tuple[dict, str, float]]:
    """(line, truth text, similarity) for the body lines of one page. `png` defaults to data/real/<stem>.png;
    `lines` (dicts with `text` and `box`) skips the OCR run when the caller already has them."""
    if lines is None:
        lines = ocr_lines(png or DATA / "real" / f"{stem}.png", tessdata_dir)
    comp = [STANDALONE_NUMBER.sub("", re.sub(r"\s+", "", ln["text"])) for ln in lines]
    hits = []
    for i, c in enumerate(comp):
        if len(c) >= 12:
            a = fuzz.partial_ratio_alignment(c, compact, score_cutoff=70)
            if a:
                hits.append((i, a.dest_start, a.dest_end))
    if len(hits) < 3:
        return []
    starts = sorted(h[1] for h in hits)
    median = starts[len(starts) // 2]
    hits = [h for h in hits if abs(h[1] - median) < 6000]
    first, last = hits[0][0], hits[-1][0]
    body = list(range(first, last + 1))
    lo, hi = max(0, min(h[1] for h in hits) - 400), min(len(compact), max(h[2] for h in hits) + 400)
    window = compact[lo:hi]
    src = "".join(comp[i] for i in body)
    ops = Levenshtein.opcodes(src, window)

    def dest_of(src_pos: int) -> int:
        for op in ops:
            if op.src_start <= src_pos <= op.src_end:
                if op.tag == "equal" or op.tag == "replace":
                    off = min(src_pos - op.src_start, op.dest_end - op.dest_start)
                    return op.dest_start + off
                return op.dest_start if op.tag == "insert" else op.dest_start
        return len(window)

    out, pos = [], 0
    bounds = []
    for i in body:
        bounds.append((i, dest_of(pos), dest_of(pos + len(comp[i]))))
        pos += len(comp[i])
    for k, (i, d0, d1) in enumerate(bounds):
        if STANDALONE_NUMBER.search(re.sub(r"\s+", " ", lines[i]["text"])) or len(comp[i]) < 8:
            continue
        # snap to syllable starts in the compact text, then cut the original (with spaces)
        a = _syllable_start(compact, lo + d0)
        b = _syllable_start(compact, lo + d1) if k + 1 < len(bounds) else lo + d1
        truth = cst[index[a] : (index[b] if b < len(index) else len(cst))].strip()
        if not truth:
            continue
        sim = 1 - Levenshtein.normalized_distance(comp[i], re.sub(r"\s+", "", truth))
        if sim >= MIN_SIMILARITY:
            out.append((lines[i], truth, sim))
    return out


def import_aligned() -> None:
    best = next(m for m in models.all_models() if m.id == "best:mya")
    n_all, sims = 0, []
    for name, fname in BOOKS.items():
        cst = cst_book(fname)
        compact, index = [], []
        for i, ch in enumerate(cst):
            if not ch.isspace():
                compact.append(ch)
                index.append(i)
        compact = "".join(compact)
        for png in sorted(REAL_DIR.glob(f"{name}-p[0-9][0-9][0-9].png")):
            if (REAL_DIR / f"{png.stem}.txt").exists():
                continue  # a person already corrected this page; leave it
            res = align_page(png.stem, cst, compact, index, best.tessdata_dir)
            page = Image.open(png).convert("L")
            for j, (ln, truth, sim) in enumerate(res):
                x0, y0, x1, y1 = ln["box"]
                crop = page.crop((max(0, x0 - 10), max(0, y0 - 10), x1 + 10, y1 + 10))
                stem = f"{png.stem}-l{j:02d}"
                crop.save(REAL_DIR / f"{stem}.png")
                (REAL_DIR / f"{stem}.json").write_text(json.dumps({
                    "psm": 7, "kind": "line", "font_kind": "real-scan-pali", "font": name, "truth_unicode": truth, "truth_legacy": "",
                    "truth_source": f"aligned to {fname} (automatic), draft similarity {sim:.2f}"}, ensure_ascii=False), encoding="utf-8")
                sims.append(sim)
            print(f"{png.stem}: {len(res)} body lines kept")
            n_all += len(res)
    if sims:
        print(f"{n_all} lines; mean draft-vs-truth similarity {sum(sims) / len(sims):.2f}")
