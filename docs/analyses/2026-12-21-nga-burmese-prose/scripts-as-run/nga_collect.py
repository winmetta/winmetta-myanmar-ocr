"""OCR every page of a real Burmese scan and record every aa sign (U+102B / U+102C) with its context, for the plain-nga study.

    uv run python scripts/nga_collect.py --book prose-kachin-towns --pages 1-38 --workers 8
    uv run python scripts/nga_collect.py --book nissaya-parajika --pages 20-39

Reads data/real-src/<book>/book.pdf (read only), writes only under data/nga-prose/<book>/:
  pages/pNNN.txt   the OCR text of the page (Tesseract best:mya, psm 6, 200 dpi)
  crops/*.png      small crops of the line around a sign (kept inside data/)
  signs.jsonl      one line per aa sign read on the page, with context, box, OCR call and the rule's expectation
Resumable (pages already in done.txt are skipped). Page images are deleted after use.
"""

import argparse
import json
import multiprocessing as mp
import os
import random
import re
import time

from PIL import Image

from winmetta_myanmar_ocr import models
from winmetta_myanmar_ocr.aa_evidence import CONS, MEDIALS, ocr_lines_hocr, render
from winmetta_myanmar_ocr.paths import DATA

OUT = DATA / "nga-prose"
SRC = DATA / "real-src"
SRC2 = DATA / "nga-prose-src"  # the four books added after the first run
TALL, SHORT = "\u102b", "\u102c"
TALL_HEADS = set("ခဂငဒပဝ")  # modern rule: tall after these with no medial
TALL_MEDIAL = {"ဒွ", "ခွ", "ဝှ"}  # decided exceptions: tall even with a medial
SEED = 20261221
SHORT_CAP_PER_PAGE = 15  # crops kept for settled short controls (the rest are counted only)


def expected(head: str, medials: str) -> str:
    if head + medials in TALL_MEDIAL:
        return "tall"
    return "tall" if (head in TALL_HEADS and not medials) else "short"


def signs_in_line(chars: list[tuple[str, list[int], float]]):
    """Yield (index, context) for every aa sign of a line, with the head consonant and the kind of syllable."""
    t = "".join(c for c, _, _ in chars)
    for k, ch in enumerate(t):
        if ch not in (TALL, SHORT):
            continue
        j = k
        e = j > 0 and t[j - 1] == "\u1031"
        if e:
            j -= 1
        med = ""
        while j > 0 and t[j - 1] in MEDIALS:
            med = t[j - 1] + med
            j -= 1
        h = j - 1
        if h < 0 or t[h] not in CONS:
            yield k, {"kind": "nohead", "head": "", "medials": med, "e": e, "h": None, "t": t}
            continue
        kind, head = "plain", t[h]
        if h >= 1 and t[h - 1] == "\u1039":
            kind = "stack"
        if t[max(0, h - 3) : h] == "\u1004\u103a\u1039":
            kind = "kinzi"
        yield k, {"kind": kind, "head": head, "medials": med, "e": e, "h": h, "t": t}


def process_page(job):
    book, page = job
    try:
        return _process_page(book, page)
    except Exception as ex:  # keep the run going; the page is reported
        return {"page": page, "signs": [], "error": repr(ex)[:200], "secs": 0}


def _process_page(book, page):
    t0 = time.time()
    d = OUT / book
    (d / "pages").mkdir(parents=True, exist_ok=True)
    (d / "crops").mkdir(parents=True, exist_ok=True)
    best = next(m for m in models.all_models() if m.id == "best:mya")
    tmp = d / f".tmp-p{page:03d}"
    pdf = SRC / book / "book.pdf"
    if not pdf.exists():
        pdf = SRC2 / book / "book.pdf"
    png = render(pdf, page, tmp)
    try:
        lines = ocr_lines_hocr(png, best.tessdata_dir)
        (d / "pages" / f"p{page:03d}.txt").write_text("\n".join(l["text"] for l in lines) + "\n", encoding="utf-8")
        im = Image.open(png).convert("L")
        rng = random.Random(f"{SEED}-{book}-{page}")
        out = []
        for j, ln in enumerate(lines):
            chars = ln["chars"]
            x0, y0, x1, y1 = ln["box"]
            for k, ctx in signs_in_line(chars):
                t = ctx.pop("t")
                h = ctx.pop("h")
                call = "tall" if t[k] == TALL else "short"
                rec = {"id": f"{book}-p{page:03d}-l{j:02d}-c{k}", "book": book, "page": page, "line": j, "kind": ctx["kind"], "head": ctx["head"],
                       "medials": ctx["medials"], "e": ctx["e"], "ocr": call, "conf": round(chars[k][2], 1),
                       "lbox": [x0, y0, x1, y1], "ctx": t[max(0, k - 6) : k + 5], "before": t[max(0, k - 4) : k - len(ctx["medials"]) - (1 if ctx["e"] else 0)] if h is not None else ""}
                if ctx["kind"] == "plain":
                    rec["expected"] = expected(ctx["head"], ctx["medials"])
                aa = chars[k][1]
                rec["aa_box"] = None
                rec["line_h"] = y1 - y0
                keep = True
                if ctx["kind"] == "plain" and ctx["head"] not in "ငခဂပဝဒ" and not ctx["medials"] and call == "short" and rng.random() > SHORT_CAP_PER_PAGE / 60:
                    keep = False  # plenty of settled short controls: crop only a share of them
                rec["crop"] = keep
                if keep:
                    hc = chars[h][1] if h is not None else aa
                    cx0, cx1 = max(0, min(hc[0], aa[0]) - 90), min(im.width, max(hc[2], aa[2]) + 90)
                    cy0, cy1 = max(0, y0 - 6), min(im.height, y1 + 6)
                    im.crop((cx0, cy0, cx1, cy1)).save(d / "crops" / f"{rec['id']}.png")
                    rec["aa_box"] = [aa[0] - cx0, aa[1] - cy0, aa[2] - cx0, aa[3] - cy0]
                    rec["syl_box"] = [min(hc[0], aa[0]) - cx0, min(hc[1], aa[1]) - cy0, max(hc[2], aa[2]) - cx0, max(hc[3], aa[3]) - cy0]
                out.append(rec)
        return {"page": page, "signs": out, "secs": round(time.time() - t0, 1), "lines": len(lines)}
    finally:
        png.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True)
    ap.add_argument("--pages", required=True, help="first-last, 1-based")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    os.environ["OMP_THREAD_LIMIT"] = "1"
    d = OUT / a.book
    d.mkdir(parents=True, exist_ok=True)
    done_file = d / "done.txt"
    done = set(map(int, done_file.read_text().split())) if done_file.exists() else set()
    lo, hi = map(int, a.pages.split("-"))
    jobs = [(a.book, p) for p in range(lo, hi + 1) if p not in done]
    print(f"{len(jobs)} pages of {a.book}", flush=True)
    t0, n = time.time(), 0
    with mp.Pool(a.workers) as pool, (d / "signs.jsonl").open("a", encoding="utf-8") as f, done_file.open("a") as df:
        for r in pool.imap_unordered(process_page, jobs):
            if r.get("error"):
                print("page", r["page"], "ERROR", r["error"], flush=True)
                continue
            for s in r["signs"]:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
            f.flush()
            df.write(f"{r['page']}\n")
            df.flush()
            n += len(r["signs"])
            print(f"p{r['page']}: {len(r['signs'])} signs, {r['secs']}s ({time.time() - t0:.0f}s elapsed, {n} total)", flush=True)
    print(f"done {len(jobs)} pages in {time.time() - t0:.0f}s, {n} signs")


if __name__ == "__main__":
    main()
