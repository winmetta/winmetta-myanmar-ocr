"""Plain င + aa sign in the PDF text layers of the four extra books (spelling chosen by the typist, not the printed shape).

    uv run python scripts/nga_textlayer.py

Win Innwa text layers are converted to Unicode with winmetta-platform's converter (scripts/convert.mjs) and never written out as Win Innwa.
Reads data/nga-prose-src/<name>/book.pdf (read only). Writes data/nga-prose/textlayer.json (counts and short Unicode contexts).
"""
import collections
import json
import re
import subprocess

from winmetta_myanmar_ocr.legacy import convert_batch
from winmetta_myanmar_ocr.paths import DATA

BOOKS = {"constitution-2008": "win-innwa", "mhyaw-lin-chet": "win-innwa", "shwe-gyin-nikaya": "unicode", "sape-wutsan-3": "unicode"}
PAT = re.compile("(?<![\u1039\u103a])င([\u103b-\u103e]*)(ေ?)([\u102b\u102c])([း့]?)")


def main():
    out = {}
    for b, enc in BOOKS.items():
        raw = subprocess.run(["pdftotext", str(DATA / "nga-prose-src" / b / "book.pdf"), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        lines = [l for l in raw.splitlines() if l.strip()]
        uni = [r["text"] for r in convert_batch(lines, enc, "unicode")] if enc != "unicode" else lines
        c, ctx = collections.Counter(), collections.defaultdict(list)
        for pg, u in enumerate(uni):
            for m in PAT.finditer(u):
                med = m.group(1)
                kind = "ငှ" if "ှ" in med else "ငြ" if "ြ" in med else "င" if not med else "င+" + med
                key = f"{kind}{'ေ' if m.group(2) else ''}|{'tall' if m.group(3) == chr(0x102b) else 'short'}{m.group(4)}"
                c[key] += 1
                if len(ctx[key]) < 6:
                    ctx[key].append(u[max(0, m.start() - 4) : m.end() + 3])
        out[b] = {"encoding": enc, "lines": len(lines), "myanmar_chars_after_conversion": sum(len(re.findall("[\u1000-\u109f]", u)) for u in uni), "counts": dict(c), "contexts": ctx}
        print(b, enc, out[b]["myanmar_chars_after_conversion"], dict(c))
    (DATA / "nga-prose/textlayer.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
