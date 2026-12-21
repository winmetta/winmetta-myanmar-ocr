"""Plain င + aa sign in the poetry book's Zawgyi text layer, and what the page prints there.

    uv run python scripts/nga_poetry.py

Two separate facts per example:
  text layer = the code point the typist/PDF holds after င (U+102B tall or U+102C short), read from the Zawgyi text layer
               and converted to Unicode with winmetta-platform's converter (scripts/convert.mjs); Zawgyi text is never written to outputs.
  printed    = what the page actually shows. The PDF draws the text with the font Zawgyi-One, which has a separate glyph for each
               code point, so the glyph normally follows the code point. This is checked two ways: a Tesseract (best:mya) reading of
               the word image, and the person looking at the crops in the review pack.
Writes data/nga-prose/poetry-ngwe-taye/{crops/,items.jsonl} and data/nga-prose/pack/poetry.html (crops stay inside data/).
"""

import hashlib
import html
import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter

from PIL import Image

from winmetta_myanmar_ocr import models
from winmetta_myanmar_ocr.legacy import convert_batch
from winmetta_myanmar_ocr.paths import DATA, TESSERACT

PDF = DATA / "real-src/poetry-ngwe-taye/book.pdf"
OUT = DATA / "nga-prose/poetry-ngwe-taye"
DPI = 300
PLAIN = re.compile("(?<![\u1039\u103a])င(ေ?)([\u102b\u102c])")
NS = {"x": "http://www.w3.org/1999/xhtml"}


def words():
    xml = subprocess.run(["pdftotext", "-bbox", str(PDF), "-"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    xml = re.sub(r"<!DOCTYPE[^>]*>", "", xml)
    root = ET.fromstring(xml)
    for pi, page in enumerate(root.iterfind(".//x:page", NS), 1):
        for w in page.iterfind("x:word", NS):
            yield pi, w.text or "", tuple(float(w.attrib[k]) for k in ("xMin", "yMin", "xMax", "yMax"))


def main():
    (OUT / "crops").mkdir(parents=True, exist_ok=True)
    ws = [(p, t, b) for p, t, b in words() if re.search("[\u1000-\u109f]", t)]
    uni = convert_batch([t for _, t, _ in ws], "zawgyi", "unicode")
    hits = [(p, z, u["text"], b) for (p, z, b), u in zip(ws, uni) if PLAIN.search(u["text"])]
    print(len(ws), "Myanmar words;", len(hits), "with plain င + aa")
    best = next(m for m in models.all_models() if m.id == "best:mya")
    items, pages = [], {}
    for p, z, u, b in hits:
        if p not in pages:
            png = OUT / f".p{p}"
            subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-png", "-singlefile", "-f", str(p), "-l", str(p), str(PDF), str(png)], check=True)
            pages[p] = Image.open(png.with_suffix(".png")).convert("L")
            png.with_suffix(".png").unlink()
        s = DPI / 72
        im = pages[p].crop((max(0, int(b[0] * s) - 12), max(0, int(b[1] * s) - 12), int(b[2] * s) + 12, int(b[3] * s) + 12))
        iid = f"poetry-p{p:03d}-{hashlib.sha1((u + str(b)).encode()).hexdigest()[:6]}"
        im.save(OUT / "crops" / f"{iid}.png")
        m = PLAIN.search(u)
        layer = "tall" if m.group(2) == "\u102b" else "short"
        # a Tesseract reading of the word image (independent of the text layer)
        t = subprocess.run([TESSERACT, str(OUT / "crops" / f"{iid}.png"), "stdout", "--tessdata-dir", str(best.tessdata_dir), "-l", "mya", "--psm", "7"],
                           capture_output=True, text=True, encoding="utf-8", env={**os.environ, "OMP_THREAD_LIMIT": "1"}, check=False).stdout.strip()
        tm = PLAIN.search(t)
        read = "n/a (no င+aa in the reading)" if not tm else ("tall" if tm.group(2) == "\u102b" else "short")
        # Unicode form of the word, with the following suffix
        ctx = u[max(0, m.start() - 4) : m.end() + 3]
        items.append({"id": iid, "page": p, "unicode": u, "ctx": ctx, "e": bool(m.group(1)), "text_layer": layer, "tesseract_on_image": read, "tesseract_text": t})
    (OUT / "items.jsonl").write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8")
    c = Counter((i["e"], i["text_layer"]) for i in items)
    r = Counter((i["text_layer"], i["tesseract_on_image"][:3]) for i in items)
    print("text layer (with ေ?, call):", dict(c))
    print("text layer vs tesseract on the word image:", dict(r))
    # review page
    css = open(DATA / "nga-prose/pack/index.html", encoding="utf-8").read().split("<style>")[1].split("</style>")[0]
    js = "const KEY='nga-review-v1';" + "const S=JSON.parse(localStorage.getItem(KEY)||'{}');function mark(id,v){S[id]=v;localStorage.setItem(KEY,JSON.stringify(S));paint(id);}function paint(id){const c=document.getElementById('c_'+id);if(!c)return;c.querySelectorAll('button').forEach(b=>{b.className=(S[id]==b.dataset.v)?'sel-'+b.dataset.v:''});}function dl(){const b=new Blob([JSON.stringify(S,null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='nga-decisions.json';a.click();}document.querySelectorAll('.card').forEach(c=>paint(c.id.slice(2)));"
    body = [f"<!doctype html><meta charset=utf-8><title>poetry-ngwe-taye</title><style>{css}</style><body><h1>Poetry book (Zawgyi-One text layer): {len(items)} words with plain င + aa</h1>",
            "<p><a href='index.html'>all pages</a> &middot; <button onclick='dl()'>download my decisions (JSON)</button></p>",
            "<p>Text layer (typist's code point) and Tesseract's reading of the image are separate facts from what you see. Find the င + aa sign in the word image and press the button for the printed shape (tall ါ or short ာ). No box is drawn: the PDF text layer gives word boxes only.</p><div class='grid'>"]
    for i in sorted(items, key=lambda i: (i["text_layer"] == "tall", i["tesseract_on_image"] == i["text_layer"], i["page"])):
        body.append(f"<div class='card' id='c_{i['id']}'><img src='../poetry-ngwe-taye/crops/{i['id']}.png' style='height:70px'><div class='cap'><b>{html.escape(i['ctx'])}</b> p{i['page']}<br>text layer: {i['text_layer']} &middot; Tesseract on image: {html.escape(i['tesseract_on_image'])}</div>"
                    f"<div class='btn'><button data-v='tall' onclick=\"mark('{i['id']}','tall')\">tall ါ</button><button data-v='short' onclick=\"mark('{i['id']}','short')\">short ာ</button><button data-v='unclear' onclick=\"mark('{i['id']}','unclear')\">unclear</button><button data-v='skip' onclick=\"mark('{i['id']}','skip')\">not this syllable</button></div></div>")
    body.append(f"</div><script>{js}</script>")
    (DATA / "nga-prose/pack/poetry.html").write_text("\n".join(body), encoding="utf-8")


if __name__ == "__main__":
    main()
