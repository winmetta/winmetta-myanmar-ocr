"""Pilot: align sampled pages of a KBRL Sixth Synod scan with the CST text (run with `uv run python scripts/kbrl_pilot.py`).

Reads the PDF from the private repo's local cache (read-only; never copied into a repo) and writes only under
data/kbrl-pilot/. Pages: a seeded sample of the body. Output: page images, line crops with .json sidecars
(automatic truth, font kind real-scan-pali) and a yield report.
"""

import json
import random
import statistics
import subprocess
import sys

from PIL import Image

from winmetta_myanmar_ocr import models
from winmetta_myanmar_ocr.align import MIN_SIMILARITY, align_page, cst_book
from winmetta_myanmar_ocr.paths import DATA, WORKSPACE

PDF = WORKSPACE / "winmetta-platform-private/download/.cache/dhamma-books/Tripitaka Pali Texts in Sixth Synod Edition/kbrl.gov.mm/000001.pdf"
CST_FILE = "vin01m.mul.xml"  # Parajika Pali
OUT = DATA / "kbrl-pilot"
DPI, N_PAGES, SEED, SPAN = 200, 20, 20261221, (12, 420)


def main() -> None:
    if not PDF.exists():
        sys.exit(f"missing {PDF}")
    OUT.mkdir(exist_ok=True)
    best = next(m for m in models.all_models() if m.id == "best:mya")
    cst = cst_book(CST_FILE)
    compact, index = [], []
    for i, ch in enumerate(cst):
        if not ch.isspace():
            compact.append(ch)
            index.append(i)
    compact = "".join(compact)
    pages = sorted(random.Random(SEED).sample(range(SPAN[0], SPAN[1] + 1), N_PAGES))
    per_page, sims = {}, []
    for p in pages:
        stem = f"kbrl-000001-p{p:03d}"
        png = OUT / f"{stem}.png"
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "-singlefile", "-f", str(p), "-l", str(p), str(PDF), str(OUT / stem)], check=True)
        res = align_page(stem, cst, compact, index, best.tessdata_dir, png=png)
        page = Image.open(png).convert("L")
        for j, (ln, truth, sim) in enumerate(res):
            x0, y0, x1, y1 = ln["box"]
            crop = page.crop((max(0, x0 - 10), max(0, y0 - 10), x1 + 10, y1 + 10))
            crop.save(OUT / f"{stem}-l{j:02d}.png")
            (OUT / f"{stem}-l{j:02d}.json").write_text(json.dumps({"truth_unicode": truth, "similarity": round(sim, 3), "draft": ln["text"], "truth_source": f"aligned to {CST_FILE} (automatic)"}, ensure_ascii=False), encoding="utf-8")
            sims.append(sim)
        per_page[p] = len(res)
        print(f"p{p}: {len(res)} lines kept", flush=True)
    kept = sum(per_page.values())
    zero = [p for p, n in per_page.items() if n == 0]
    print(f"\n{kept} lines from {N_PAGES} pages ({kept / N_PAGES:.1f}/page); pages with none: {zero}")
    if sims:
        print(f"similarity draft vs truth: mean {statistics.mean(sims):.2f}, median {statistics.median(sims):.2f}, min {min(sims):.2f} (cut-off {MIN_SIMILARITY})")
        print(f"estimate for 427 pages of this volume: about {round(kept / N_PAGES * 400)} lines; 40 volumes: about {round(kept / N_PAGES * 400 * 40 / 1000)}k lines (very rough)")


if __name__ == "__main__":
    main()
