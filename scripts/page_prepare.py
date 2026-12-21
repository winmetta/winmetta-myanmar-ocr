"""Stage 1 of the page comparison (run with `uv run python scripts/page_prepare.py`).

Re-renders the poetry pages used for the line benchmark at 200 dpi and writes, per page,
data/pages/<id>.png and <id>.truth.json: truth lines in reading order with pixel boxes
(from the PDF text layer, Zawgyi converted to Unicode). Truth is automatic, not proofread.
"""

import json
import re

from winmetta_myanmar_ocr import real
from winmetta_myanmar_ocr.legacy import convert_batch
from winmetta_myanmar_ocr.paths import DATA, REAL_DIR

OUT = DATA / "pages"
NAME = "poetry-ngwe-taye"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pdf = real.SRC_DIR / NAME / "book.pdf"
    pages = sorted({int(m.group(1)) for p in REAL_DIR.glob(f"{NAME}-p*-l*.png") if (m := re.search(r"-p(\d+)-l", p.name))})
    s = real.DPI / 72
    for page in pages:
        page_id = f"{NAME}-p{page:03d}"
        real._render(pdf, page, OUT / page_id)
        lines = [(t, b) for t, b in real._text_lines(pdf, page) if len(real.MYANMAR.findall(t)) >= 6 and not re.search(r"[A-Za-z0-9@.]", t)]
        uni = convert_batch([t for t, _ in lines], "zawgyi", "unicode")
        truth = []
        for (_, (x0, y0, x1, y1)), u in zip(lines, uni, strict=True):
            if len(u["text"].replace(" ", "")) >= 5:
                truth.append({"text": u["text"], "box": [x0 * s, y0 * s, x1 * s, y1 * s]})
        truth.sort(key=lambda t: (t["box"][1], t["box"][0]))
        (OUT / f"{page_id}.truth.json").write_text(json.dumps(truth, ensure_ascii=False), encoding="utf-8")
        print(page_id, len(truth), "truth lines")


if __name__ == "__main__":
    main()
