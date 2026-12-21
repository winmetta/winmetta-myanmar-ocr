"""Stage 3: score page-level pipelines (run with `uv run python scripts/page_score.py`).

Needs stages 1 and 2 (page_prepare.py, page_detect.py) and data/pages/pylaia_decoded.txt.
Pipelines, all scored as CER of the whole page text (whitespace removed, NFC) against the text-layer truth:
  tess-page-psm3   Tesseract best:mya, its own layout analysis
  tess-page-psm6   Tesseract best:mya, one uniform block
  ppdet+tess       PP-OCR detector lines, Tesseract best:mya psm 7 per line
  ppdet+pylaia     PP-OCR detector lines, our small PyLaia model
  oracle+tess      truth boxes (perfect segmentation), Tesseract best:mya psm 7 per line
Also reports detector recall and precision at IoU 0.5 against the truth boxes.
"""

import json
from concurrent.futures import ThreadPoolExecutor

from PIL import Image
from rapidfuzz.distance import Levenshtein

from winmetta_myanmar_ocr.models import all_models
from winmetta_myanmar_ocr.paths import DATA
from winmetta_myanmar_ocr.report import norm, norm_nopunct
from winmetta_myanmar_ocr.run import _ocr

PAGES = DATA / "pages"
BEST = next(m for m in all_models() if m.id == "best:mya")


def iou(a, b) -> float:
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def tess(path: str, psm: int) -> str:
    return _ocr({"image_id": path, "path": path, "psm": psm}, BEST)["output"]


def main() -> None:
    pylaia = {}
    for line in (PAGES / "pylaia_decoded.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split(" ")
        pylaia[parts[0]] = "".join(parts[1:])

    ids = sorted(p.name.removesuffix(".truth.json") for p in PAGES.glob("*.truth.json"))
    totals: dict[str, list[int]] = {}
    det = [0, 0, 0, 0]  # matched truth, truth, matched detected, detected

    def add(name: str, out: str, truth: str) -> None:
        t = totals.setdefault(name, [0, 0, 0])
        t[0] += Levenshtein.distance(norm(out), norm(truth))
        t[1] += len(norm(truth))
        t[2] += Levenshtein.distance(norm_nopunct(out), norm_nopunct(truth))

    with ThreadPoolExecutor(6) as pool:
        for pid in ids:
            truth = json.loads((PAGES / f"{pid}.truth.json").read_text(encoding="utf-8"))
            boxes = json.loads((PAGES / f"{pid}.boxes.json").read_text(encoding="utf-8"))
            truth_text = "".join(t["text"] for t in truth)

            det[0] += sum(any(iou(t["box"], b) >= 0.5 for b in boxes) for t in truth)
            det[1] += len(truth)
            det[2] += sum(any(iou(tb["box"], b) >= 0.5 for tb in truth) for b in boxes)
            det[3] += len(boxes)

            rel = f"pages/{pid}.png"
            f3, f6 = pool.submit(tess, rel, 3), pool.submit(tess, rel, 6)
            line_rel = [f"pages/lines/{pid}-l{i:02d}.png" for i in range(len(boxes))]
            line_jobs = [pool.submit(tess, p, 7) for p in line_rel if (DATA / p).exists()]

            page = Image.open(PAGES / f"{pid}.png")
            oracle_rel = []
            for i, t in enumerate(truth):
                x0, y0, x1, y1 = (int(v) for v in t["box"])
                crop = page.crop((max(0, x0 - 8), max(0, y0 - 8), x1 + 8, y1 + 8))
                (PAGES / "oracle").mkdir(exist_ok=True)
                crop.save(PAGES / "oracle" / f"{pid}-l{i:02d}.png")
                oracle_rel.append(f"pages/oracle/{pid}-l{i:02d}.png")
            oracle_jobs = [pool.submit(tess, p, 7) for p in oracle_rel]

            add("tess-page-psm3", f3.result(), truth_text)
            add("tess-page-psm6", f6.result(), truth_text)
            add("ppdet+tess", "".join(j.result() for j in line_jobs), truth_text)
            add("ppdet+pylaia", "".join(pylaia.get(f"{pid}-l{i:02d}", "") for i in range(len(boxes))), truth_text)
            add("oracle+tess", "".join(j.result() for j in oracle_jobs), truth_text)
            print(pid, "done", flush=True)

    lines = [
        "| pipeline | CER | CER ignoring punctuation |",
        "|---|---|---|",
        *(f"| {k} | {100 * e / n:.1f}% | {100 * e2 / n:.1f}% |" for k, (e, n, e2) in totals.items()),
        "",
        f"PP-OCR detector at IoU 0.5: recall {100 * det[0] / det[1]:.1f}% ({det[0]}/{det[1]} truth lines found), "
        f"precision {100 * det[2] / det[3]:.1f}% ({det[2]}/{det[3]} detected boxes match a truth line).",
    ]
    out = "\n".join(lines)
    (PAGES / "page_scores.md").write_text(out + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
