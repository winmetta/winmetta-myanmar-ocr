"""Evidence for tall ါ (U+102B) versus short ာ (U+102C) in the PRINTED Pali Tipitaka scans.

For sampled pages of the KBRL Sixth Synod volumes and the DhammaDownload 2010 volumes (both image-only, in the private
repo's cache, read only) this finds every aa sign in the aligned CST text, records what the CST (VRI) text spells there,
what Tesseract read on the page, and where the glyph sits in the page, then saves a small context crop.
Everything is written under data/aa-evidence/ (git-ignored). Page images are deleted after use; the scan PDFs and
page images are never copied anywhere else.

    uv run python -m winmetta_myanmar_ocr.aa_evidence probe              # which CST files each volume holds
    uv run python -m winmetta_myanmar_ocr.aa_evidence collect --pages 15 # sample pages, write examples.jsonl
"""

import argparse
import functools
import html
import json
import multiprocessing as mp
import random
import re
import subprocess
import time
from pathlib import Path

from PIL import Image
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from . import models
from .align import align_page, cst_book
from .paths import CST_MYMR_RAW, DATA, TESSERACT, WORKSPACE

BOOKS = WORKSPACE / "winmetta-platform-private/download/.cache/dhamma-books"
FAMILIES = {
    "kbrl": BOOKS / "Tripitaka Pali Texts in Sixth Synod Edition/kbrl.gov.mm",
    "dd": BOOKS / "Tipitaka Pali (2010 Catalog)/dhammadownload.com",
}
OUT = DATA / "aa-evidence"
VOLMAP = OUT / "volmap.json"
EXAMPLES = OUT / "examples.jsonl"
CROPS = OUT / "crops"
DPI = 200
SEED = 20261221
MEDIALS = "\u103b\u103c\u103d\u103e"
CONS = set(chr(c) for c in range(0x1000, 0x1022))
TALL, SHORT = "\u102b", "\u102c"


def pdf_pages(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", out).group(1))


def render(pdf: Path, page: int, dest: Path) -> Path:
    subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-png", "-singlefile", "-f", str(page), "-l", str(page), str(pdf), str(dest)], check=True)
    return dest.with_suffix(".png")


CINFO = re.compile(r"x_bboxes (\d+) (\d+) (\d+) (\d+); x_conf ([\d.]+)'>(.*?)</span>", re.S)


def ocr_lines_hocr(png: Path, tessdata_dir) -> list[dict]:
    """Lines with text, box and one entry per code point: (char, bbox, conf) from tesseract's per-symbol boxes."""
    proc = subprocess.run([TESSERACT, str(png), "stdout", "--tessdata-dir", str(tessdata_dir), "-l", "mya", "--psm", "6",
                           "-c", "hocr_char_boxes=1", "-c", "tessedit_create_hocr=1"], capture_output=True, text=True, encoding="utf-8", check=True)
    lines = []
    for chunk in proc.stdout.split("<span class='ocr_line'")[1:]:
        m = re.search(r"bbox (\d+) (\d+) (\d+) (\d+)", chunk)
        words, chars = [], []
        for w in chunk.split("<span class='ocrx_word'")[1:]:
            txt = ""
            for x0, y0, x1, y1, conf, s in CINFO.findall(w):
                s = html.unescape(re.sub(r"<[^>]+>", "", s))
                txt += s
                chars += [(c, (int(x0), int(y0), int(x1), int(y1)), float(conf), len(chars)) for c in s]
            if txt.strip():
                words.append(txt)
        if words:
            lines.append({"text": " ".join(words), "box": [int(v) for v in m.groups()], "chars": [(c, b, cf) for c, b, cf, _ in chars if not c.isspace()]})
    return lines


@functools.lru_cache(maxsize=2)
def cst_compact(files: tuple[str, ...]):
    cst = " ".join(cst_book(f, CST_MYMR_RAW) for f in files)
    compact, index = [], []
    for i, ch in enumerate(cst):
        if not ch.isspace():
            compact.append(ch)
            index.append(i)
    return cst, "".join(compact), index


@functools.lru_cache(maxsize=1)
def all_mul() -> dict[str, str]:
    return {p.name: re.sub(r"\s+", "", cst_book(p.name, CST_MYMR_RAW)) for p in sorted(CST_MYMR_RAW.glob("*.mul.xml"))}


def volumes() -> list[tuple[str, str, Path]]:
    out = []
    for fam, d in FAMILIES.items():
        for pdf in sorted(d.glob("*.pdf")):
            out.append((fam, pdf.stem if fam == "kbrl" else re.sub(r"[^A-Za-z0-9]+", "-", pdf.stem)[:60], pdf))
    return out


def probe_volume(job):
    try:
        return _probe_volume(job)
    except Exception as e:  # unreadable PDF (the 2010 Mulapannasa one is known to be)
        fam, vol, pdf = job
        return {"family": fam, "volume": vol, "pdf": str(pdf.relative_to(BOOKS)), "pages": 0, "files": [], "scores": {}, "error": type(e).__name__ + " (unreadable PDF)"}


def _probe_volume(job):
    """Which mul files does this volume hold? Score 3 lines of each of 6 pages against every mul file."""
    fam, vol, pdf = job
    best = next(m for m in models.all_models() if m.id == "best:mya")
    n = pdf_pages(pdf)
    scores: dict[str, int] = {}
    tmp = OUT / "tmp" / f"probe-{fam}-{vol}"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    texts = all_mul()
    for p in [int(n * f) for f in (0.12, 0.25, 0.4, 0.55, 0.7, 0.85)]:
        png = render(pdf, max(1, p), tmp)
        lines = [l["text"].replace(" ", "") for l in ocr_lines_hocr(png, best.tessdata_dir)]
        png.unlink(missing_ok=True)
        lines = [l for l in lines if len(l) >= 25][5:8]
        for l in lines:
            for name, t in texts.items():
                s = fuzz.partial_ratio(l, t, score_cutoff=75)
                if s:
                    scores[name] = max(scores.get(name, 0), int(s))
    # keep every file that got a good hit; a volume can hold several
    files = sorted(k for k, v in scores.items() if v >= 80)
    return {"family": fam, "volume": vol, "pdf": str(pdf.relative_to(BOOKS)), "pages": n, "files": files, "scores": scores}


def find_targets(t: str):
    """Aa signs in text t: (index of the sign, index of the head consonant, context dict)."""
    for m in re.finditer("[\u102b\u102c]", t):
        k = m.start()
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
            continue
        kind, head = "plain", t[h]
        if h >= 1 and t[h - 1] == "\u1039" and h >= 2 and t[h - 2] in CONS:
            kind, head = "stack", t[h - 2] + "\u1039" + t[h]
        # kinzi: င်္ + consonant (written င ် ္ C); the stacked consonant is the head
        if t[max(0, h - 3) : h] == "\u1004\u103a\u1039":
            kind, head = "kinzi", "\u1004\u103a\u1039" + t[h]
        start = h - (len(head) - 1)
        yield k, start, {"kind": kind, "head": head, "medials": med, "e": e, "cst": t[k]}


def process_page(job):
    try:
        return _process_page(job)
    except Exception as e:  # a page that cannot be aligned (for example at the very end of a CST file) is skipped
        return {"page": job[3], "found": [], "lines": 0, "secs": 0, "file": None, "error": repr(e)[:100]}


def _process_page(job):
    fam, vol, pdf, page, files = job
    best = next(m for m in models.all_models() if m.id == "best:mya")
    t0 = time.time()
    stem = f"{fam}-{vol}-p{page:04d}"
    tmp = OUT / "tmp" / stem
    tmp.parent.mkdir(parents=True, exist_ok=True)
    png = render(pdf, page, tmp)
    try:
        lines = ocr_lines_hocr(png, best.tessdata_dir)
        probe_lines = [re.sub(r"\s+", "", l["text"]) for l in lines if len(re.sub(r"\s+", "", l["text"])) >= 25][:8]
        texts = all_mul()
        scored = {f: sum(fuzz.partial_ratio(l, texts[f], score_cutoff=80) for l in probe_lines) for f in files}
        top = max(scored, key=scored.get) if scored else None
        if not top or scored[top] == 0:
            return {"page": page, "found": [], "lines": 0, "secs": round(time.time() - t0, 1), "file": None}
        cst, compact, index = cst_compact((top,))
        res = align_page(stem, cst, compact, index, best.tessdata_dir, png=png, lines=lines)
        im = Image.open(png).convert("L")
        found = []
        for j, (ln, truth, sim) in enumerate(res):
            t = re.sub(r"\s+", "", truth)
            chars = ln["chars"]
            d = "".join(c for c, _, _ in chars)
            tmap: dict[int, int] = {}
            for op in Levenshtein.opcodes(d, t):
                if op.tag in ("equal", "replace") and op.src_end - op.src_start == op.dest_end - op.dest_start:
                    for o in range(op.dest_end - op.dest_start):
                        tmap[op.dest_start + o] = op.src_start + o
            for k, h, ctx in find_targets(t):
                if k not in tmap:
                    call, anchored = "missing", False
                else:
                    c = d[tmap[k]]
                    call = "tall" if c == TALL else "short" if c == SHORT else "other:" + c
                    # anchored: the head consonant (last char of the head) and the sign's neighbours were read as in the CST
                    hc = k - 1 - len(ctx["medials"]) - (1 if ctx["e"] else 0)
                    anchored = hc in tmap and d[tmap[hc]] == t[hc] and (not ctx["e"] or (k - 1 in tmap and d[tmap[k - 1]] == "\u1031"))
                if k not in tmap:
                    continue
                lo, hi = tmap[h] if h in tmap else tmap[k], tmap[k]
                lo = min(lo, hi)
                bx = [chars[i][1] for i in range(lo, hi + 1)]
                syl = (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))
                aa = chars[tmap[k]][1]
                x0, y0, x1, y1 = ln["box"]
                cx0, cx1 = max(0, syl[0] - 90), min(im.width, syl[2] + 90)
                cy0, cy1 = max(0, y0 - 6), min(im.height, y1 + 6)
                ex = f"{fam}-{vol}-p{page:04d}-l{j:02d}-c{k}"
                CROPS.mkdir(parents=True, exist_ok=True)
                im.crop((cx0, cy0, cx1, cy1)).save(CROPS / f"{ex}.png")
                # truth word around the sign (cut at spaces in the spaced truth)
                spaced = truth
                pos = 0
                cnt = 0
                for wi, ch in enumerate(spaced):
                    if not ch.isspace():
                        if cnt == k:
                            pos = wi
                            break
                        cnt += 1
                a = spaced.rfind(" ", 0, pos) + 1
                b = spaced.find(" ", pos)
                word = spaced[a : b if b >= 0 else len(spaced)]
                found.append({
                    "id": ex, "family": fam, "volume": vol, "page": page, "line": j, **ctx, "call": call, "anchored": anchored,
                    "conf": round(chars[tmap[k]][2], 1), "word": word, "sim": round(sim, 3),
                    "aa_box": [aa[0] - cx0, aa[1] - cy0, aa[2] - cx0, aa[3] - cy0],
                    "syl_box": [syl[0] - cx0, syl[1] - cy0, syl[2] - cx0, syl[3] - cy0],
                    "line_h": y1 - y0, "src": "aligned"})
        for e in found:
            e["cst_file"] = top
        return {"page": page, "found": found, "lines": len(res), "secs": round(time.time() - t0, 1), "file": top}
    finally:
        png.unlink(missing_ok=True)


def cmd_probe(a):
    OUT.mkdir(parents=True, exist_ok=True)
    done = json.loads(VOLMAP.read_text()) if VOLMAP.exists() else {}
    jobs = [v for v in volumes() if f"{v[0]}/{v[1]}" not in done]
    with mp.Pool(a.workers) as pool:
        for r in pool.imap_unordered(probe_volume, jobs):
            done[f"{r['family']}/{r['volume']}"] = r
            print(r["family"], r["volume"], r["pages"], "pages ->", r["files"], flush=True)
            VOLMAP.write_text(json.dumps(done, ensure_ascii=False, indent=1))


def cmd_collect(a):
    vm = json.loads(VOLMAP.read_text())
    jobs = []
    for key, v in sorted(vm.items()):
        if not v["files"] or (a.only and not any(o in key for o in a.only)):
            continue
        n = v["pages"]
        pdf = FAMILIES[v["family"]] / Path(v["pdf"]).name
        pool_pages = list(range(8, n - 4))
        rng_v = random.Random(f"{SEED}-{key}-{a.tag}" if a.tag else f"{SEED}-{key}")
        for p in sorted(rng_v.sample(pool_pages, min(a.pages, len(pool_pages)))):
            jobs.append((v["family"], v["volume"], pdf, p, v["files"]))
    print(len(jobs), "pages", flush=True)
    t0 = time.time()
    seen = set()
    if EXAMPLES.exists() and not a.fresh:
        seen = {(json.loads(l)["family"], json.loads(l)["volume"], json.loads(l)["page"]) for l in EXAMPLES.open(encoding="utf-8")}
    jobs = [j for j in jobs if (j[0], j[1], j[3]) not in seen]
    if a.fresh:
        EXAMPLES.write_text("")
    n_ex = 0
    with mp.Pool(a.workers) as pool, EXAMPLES.open("a", encoding="utf-8") as f:
        for i, r in enumerate(pool.imap_unordered(process_page, jobs), 1):
            for e in r["found"]:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            n_ex += len(r["found"])
            if i % 20 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} pages, {n_ex} aa examples, {time.time() - t0:.0f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe")
    p.add_argument("--workers", type=int, default=6)
    p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("collect")
    p.add_argument("--pages", type=int, default=15, help="pages sampled per volume")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--only", nargs="*")
    p.add_argument("--fresh", action="store_true")
    p.add_argument("--tag", default="", help="extra seed tag: a second, different sample of pages (already collected pages are skipped)")
    p.set_defaults(fn=cmd_collect)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
