"""Mark OCR lines that are really English (the constitution and some other books are bilingual; Tesseract's Myanmar model reads Latin text as Myanmar letters).

    uv run python scripts/nga_english.py

For each of the four extra books, finds the lines of the PDF's own text layer that are English (at least 2 words of 3+ letters, 60% of them in /usr/share/dict/words),
and writes data/nga-prose/<book>/english_lines.json = {page: [[x0,y0,x1,y1] in 200 dpi pixels, ...]}. nga_pack.py drops sign records whose OCR line overlaps one.
"""
import json
import re
import subprocess
import xml.etree.ElementTree as ET

from winmetta_myanmar_ocr.paths import DATA

BOOKS = ["constitution-2008", "mhyaw-lin-chet", "shwe-gyin-nikaya", "sape-wutsan-3"]
WORDS = {w.strip().lower() for w in open("/usr/share/dict/words", encoding="utf-8", errors="ignore")}
NS = {"x": "http://www.w3.org/1999/xhtml"}
S = 200 / 72


def main():
    for b in BOOKS:
        xml = subprocess.run(["pdftotext", "-bbox-layout", str(DATA / "nga-prose-src" / b / "book.pdf"), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        xml = re.sub(r"<!DOCTYPE[^>]*>", "", xml)
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            print(b, "pdftotext -bbox-layout gave no usable XML; no English lines marked")
            (DATA / "nga-prose" / b / "english_lines.json").write_text("{}", encoding="utf-8")
            continue
        out, n = {}, 0
        for pi, page in enumerate(root.iterfind(".//x:page", NS), 1):
            for line in page.iterfind(".//x:line", NS):
                toks = [(w.text or "") for w in line.iterfind("x:word", NS)]
                alpha = [t.lower().strip(".,;:()'\"") for t in toks if len(re.sub(r"[^A-Za-z]", "", t)) >= 3]
                ok = [a for a in alpha if a in WORDS]
                if len(ok) >= 2 and len(ok) >= 0.6 * len(alpha):
                    box = [float(line.attrib[k]) * S for k in ("xMin", "yMin", "xMax", "yMax")]
                    out.setdefault(pi, []).append([round(v) for v in box])
                    n += 1
        (DATA / "nga-prose" / b / "english_lines.json").write_text(json.dumps(out), encoding="utf-8")
        print(b, n, "English lines on", len(out), "pages")


if __name__ == "__main__":
    main()
