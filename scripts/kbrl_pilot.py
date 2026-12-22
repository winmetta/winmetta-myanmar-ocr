"""Pilot: align sampled pages of two KBRL Sixth Synod PDFs with the CST text (run with `uv run python scripts/kbrl_pilot.py`).

Two sources, kept apart by file prefix and by the `source` field in each .json sidecar:
- `kbrl-scan`: the scanned print edition (96 dpi page images).
- `kbrl-computer-edition`: the computer edition, clean typeset pages with no text layer. Extra data only; it is
  not a stand-in for old printed books, so score or train it separately.

Reads the PDFs from the private repo's local cache (read-only; never copied into a repo) and writes only under
data/kbrl-pilot/. Pages: a seeded sample of each body. Output: page images, line crops with .json sidecars
(automatic truth, font kind real-scan-pali) and a yield report per source.
"""

import json
import random
import re
import statistics
import subprocess
import sys
from pathlib import Path

from PIL import Image

from winmetta_myanmar_ocr import models
from winmetta_myanmar_ocr.align import MIN_SIMILARITY, align_page, cst_book
from winmetta_myanmar_ocr.paths import DATA, WORKSPACE

BOOKS = WORKSPACE / "winmetta-platform-private/download/.cache/dhamma-books"
# (source label, output file prefix, PDF). Both hold the Parajika volume.
SOURCES = [
    ("kbrl-scan", "kbrl-000001", BOOKS / "Tripitaka Pali Texts in Sixth Synod Edition/kbrl.gov.mm/000001.pdf"),
    ("kbrl-computer-edition", "computer-004258", BOOKS / "Tripitaka Pali Texts of Sixth Synod (Computer Edition)/kbrl.gov.mm/004258.pdf"),
]
CST_FILE = "vin01m.mul.xml"  # Parajika Pali
OUT = DATA / "kbrl-pilot"
DPI, N_PAGES, SEED = 200, 20, 20261221
FIRST_PAGE, TAIL_PAGES = 12, 7  # sample the body: skip the front matter and the last pages


def page_count(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", info, flags=re.M).group(1))


def run_source(source: str, prefix: str, pdf: Path, cst: str, compact: str, index: list[int], tessdata_dir) -> None:
    n_pages = page_count(pdf)
    pages = sorted(random.Random(SEED).sample(range(FIRST_PAGE, n_pages - TAIL_PAGES + 1), N_PAGES))
    per_page, sims = {}, []
    for p in pages:
        stem = f"{prefix}-p{p:03d}"
        png = OUT / f"{stem}.png"
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "-singlefile", "-f", str(p), "-l", str(p), str(pdf), str(OUT / stem)], check=True)
        res = align_page(stem, cst, compact, index, tessdata_dir, png=png)
        page = Image.open(png).convert("L")
        for j, (ln, truth, sim) in enumerate(res):
            x0, y0, x1, y1 = ln["box"]
            crop = page.crop((max(0, x0 - 10), max(0, y0 - 10), x1 + 10, y1 + 10))
            crop.save(OUT / f"{stem}-l{j:02d}.png")
            (OUT / f"{stem}-l{j:02d}.json").write_text(json.dumps({"source": source, "truth_unicode": truth, "similarity": round(sim, 3), "draft": ln["text"], "truth_source": f"aligned to {CST_FILE} (automatic)"}, ensure_ascii=False), encoding="utf-8")
            sims.append(sim)
        per_page[p] = len(res)
        print(f"{source} p{p}: {len(res)} lines kept", flush=True)
    kept = sum(per_page.values())
    zero = [p for p, n in per_page.items() if n == 0]
    print(f"\n{source}: {kept} lines from {N_PAGES} pages ({kept / N_PAGES:.1f}/page); pages with none: {zero}")
    if sims:
        print(f"similarity draft vs truth: mean {statistics.mean(sims):.2f}, median {statistics.median(sims):.2f}, min {min(sims):.2f} (cut-off {MIN_SIMILARITY})")
        print(f"estimate for {n_pages} pages of this volume: about {round(kept / N_PAGES * (n_pages - FIRST_PAGE - TAIL_PAGES + 1))} lines (very rough)\n")


def main() -> None:
    missing = [str(pdf) for _, _, pdf in SOURCES if not pdf.exists()]
    if missing:
        sys.exit("missing " + ", ".join(missing))
    OUT.mkdir(exist_ok=True)
    best = next(m for m in models.all_models() if m.id == "best:mya")
    cst = cst_book(CST_FILE)
    index = [i for i, ch in enumerate(cst) if not ch.isspace()]
    compact = "".join(cst[i] for i in index)
    for source, prefix, pdf in SOURCES:
        run_source(source, prefix, pdf, cst, compact, index, best.tessdata_dir)


if __name__ == "__main__":
    main()
