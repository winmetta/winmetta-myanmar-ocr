"""Glyph check, counts and review pack for plain ငါ vs ငာ in the Burmese prose scans (reads data/nga-prose/<book>/signs.jsonl).

    uv run python scripts/nga_pack.py

Glyph check: as in the earlier aa study (winmetta_myanmar_ocr.aa_pack), a logistic regression on the pixels of the sign itself,
but trained per BOOK on that book's own settled control syllables (plain ခ ဂ ပ ဝ = tall, plain က တ မ န ရ သ လ ယ = short, where the OCR
call agrees with the settled spelling). Open contexts are never used for training. Held-out accuracy (split by page) is reported.
Writes data/nga-prose/{summary.json, counts.md, deviations.md, pack/}. Nothing is written outside data/nga-prose/.
"""

import collections
import hashlib
import html
import json
import random
import re
import sys
from pathlib import Path

import numpy as np

from winmetta_myanmar_ocr import aa_pack
from winmetta_myanmar_ocr.paths import DATA

OUT = DATA / "nga-prose"
PACK = OUT / "pack"
BOOKS = ["nissaya-parajika", "prose-kachin-towns", "constitution-2008", "mhyaw-lin-chet", "shwe-gyin-nikaya", "sape-wutsan-3"]
TALL_CTRL, SHORT_CTRL = set("ခဂပဝ"), set("ကတမနရသလယ")
TALL, SHORT = "tall", "short"


def english(r, eng):
    x0, y0, x1, y1 = r["lbox"]
    h = max(y1 - y0, 1)
    for a, b, c, d in eng.get(r["page"], []):
        if min(x1, c) > max(x0, a) and (min(y1, d) - max(y0, b)) >= 0.5 * h:
            return True
    return False


def load(book):
    rows = []
    eng = {}
    ef = OUT / book / "english_lines.json"
    if ef.exists():
        eng = {int(k): v for k, v in json.loads(ef.read_text()).items()}
    for line in (OUT / book / "signs.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        if r.get("lbox") and english(r, eng):
            continue  # a line the PDF's text layer says is English (Tesseract's Myanmar model reads Latin as Myanmar letters)
        k = int(r["id"].rsplit("-c", 1)[1])
        r["k"] = k
        rows.append(r)
    return rows


def split_test(r):
    return int(hashlib.sha1(f"{r['book']}-{r['page']}".encode()).hexdigest(), 16) % 4 == 0


def control(r):
    if r["kind"] != "plain" or r["medials"] or not r["crop"] or not r["aa_box"]:
        return None
    if r["head"] in TALL_CTRL and r["ocr"] == TALL:
        return 1
    if r["head"] in SHORT_CTRL and r["ocr"] == SHORT:
        return 0
    return None


def glyph_check(book, rows):
    aa_pack.CROPS = OUT / book / "crops"
    for r in rows:
        r["glyph_p"] = None
    feats = {}
    for r in rows:
        if r["crop"] and r["aa_box"] and (control(r) is not None or r["kind"] == "plain"):
            f = aa_pack.features(r)
            if f is not None:
                feats[r["id"]] = f
    ctrl = [(r, control(r)) for r in rows if r["id"] in feats and control(r) is not None]
    rng = random.Random(1)
    by = {0: [r for r, l in ctrl if l == 0], 1: [r for r, l in ctrl if l == 1]}
    for v in by.values():
        rng.shuffle(v)
    cap = 3000
    train = [(r, 1) for r in by[1] if not split_test(r)][:cap] + [(r, 0) for r in by[0] if not split_test(r)][:cap]
    test = [(r, 1) for r in by[1] if split_test(r)] + [(r, 0) for r in by[0] if split_test(r)]
    stats = {"controls_tall": len(by[1]), "controls_short": len(by[0]), "train": len(train), "test": len(test)}
    Xtr = np.array([feats[r["id"]] for r, _ in train])
    ytr = np.array([l for _, l in train], dtype=np.float32)
    m = aa_pack.fit(Xtr, ytr)
    Xte = np.array([feats[r["id"]] for r, _ in test])
    yte = np.array([l for _, l in test])
    p = aa_pack.predict(m, Xte)
    pred = p > 0.5
    sure = (p > 0.8) | (p < 0.2)
    stats.update({"heldout_accuracy": round(float((pred == yte).mean()), 4), "confident_fraction": round(float(sure.mean()), 3),
                  "accuracy_when_confident": round(float((pred == yte)[sure].mean()), 4),
                  "tall_as_short": int(((yte == 1) & ~pred).sum()), "short_as_tall": int(((yte == 0) & pred).sum())})
    allc = by[1][:cap] + by[0][:cap]
    m = aa_pack.fit(np.array([feats[r["id"]] for r in allc]), np.array([1] * len(by[1][:cap]) + [0] * len(by[0][:cap]), dtype=np.float32))
    for r in rows:
        f = feats.get(r["id"])
        if f is not None:
            r["glyph_p"] = float(aa_pack.predict(m, f[None])[0])
    for r in rows:
        p = r["glyph_p"]
        r["glyph"] = None if p is None else "tall" if p > 0.8 else "short" if p < 0.2 else "unsure"
    return stats


def label(r):
    """Spelling as printed by the OCR, for a plain-head sign: head + medials + ေ + sign + following suffix."""
    k = r["k"]
    c = r["ctx"]
    i = min(k, 6)
    nxt = c[i + 1 : i + 2] if len(c) > i + 1 else ""
    suffix = nxt if nxt in ("း", "့") else ""
    aa = "\u102b" if r["ocr"] == TALL else "\u102c"
    return f"{r['head']}{r['medials']}{'ေ' if r['e'] else ''}{aa}{suffix}"


def group_of(r):
    """Group key independent of the OCR's aa choice (so tall and short readings of one word fall together)."""
    s = label(r)
    return s.replace("\u102b", "A").replace("\u102c", "A")


def is_nga(r):
    return r["kind"] == "plain" and r["head"] == "င"


# --- HTML -------------------------------------------------------------------------------------------------------------

CSS = aa_pack.CSS
JS = aa_pack.JS.replace("aa-review-v1", "nga-review-v1").replace("aa-decisions", "nga-decisions")


def window(r, scale, width):
    ab, sb = r["aa_box"], r["syl_box"]
    from PIL import Image

    h = Image.open(OUT / r["book"] / "crops" / (r["id"] + ".png")).height
    off = max(0, int((ab[0] + ab[2]) / 2 * scale - width / 2))
    return (f'<div class="im" style="width:{width}px;height:{int(h * scale)}px;overflow:hidden"><img src="../{r["book"]}/crops/{r["id"]}.png" style="position:absolute;left:{-off}px;top:0;height:{int(h * scale)}px">'
            f'<div class="sy" style="left:{sb[0] * scale - off}px;top:{sb[1] * scale}px;width:{(sb[2] - sb[0]) * scale}px;height:{(sb[3] - sb[1]) * scale}px"></div>'
            f'<div class="hl" style="left:{ab[0] * scale - off}px;top:{ab[1] * scale}px;width:{(ab[2] - ab[0]) * scale}px;height:{(ab[3] - ab[1]) * scale}px"></div></div>')


def card(r, scale=2.0):
    exp = f" &middot; modern rule: {r['expected']}" if r.get("expected") else ""
    return f"""<div class="card" id="c_{r['id']}">{window(r, scale, 330)}
<div class="cap"><b>{html.escape(r['ctx'])}</b><br>OCR read: {r['ocr']} &middot; glyph check: {r['glyph'] or 'n/a'}{exp}<br>{r['book']} p{r['page']} line {r['line']}</div>
<div class="btn"><button data-v="tall" onclick="mark('{r['id']}','tall')">tall ါ</button><button data-v="short" onclick="mark('{r['id']}','short')">short ာ</button><button data-v="unclear" onclick="mark('{r['id']}','unclear')">unclear</button><button data-v="skip" onclick="mark('{r['id']}','skip')">not this syllable</button></div></div>"""


def ref_strip(refs):
    out = ["<div class='ref'><b>Reference rows (settled control syllables: tall = plain ခ ဂ ပ ဝ, short = plain က တ မ န ရ သ လ ယ; the red box marks the sign):</b>"]
    for book, d in refs.items():
        for k in ("tall", "short"):
            out.append(f"<div style='display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0'><span style='width:140px'>{book} {k}</span>" + "".join(window(r, 2.0, 150) for r in d[k]) + "</div>")
    out.append("</div>")
    return "".join(out)


def page(name, title, intro, items, refs):
    body = [f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title><style>{CSS}</style><body>", f"<h1>{html.escape(title)} &mdash; {len(items)} shown</h1>",
            f"<p>{intro} <a href='index.html'>all pages</a> &middot; <span id=cnt></span> &middot; <button onclick='dl()'>download my decisions (JSON)</button></p>",
            "<p>Look at the sign inside the red box (dashed = the syllable). Tall ါ rises above the letter's line like an upright hook; short ာ is a round sign that stays within the letter's height. Compare with the reference rows (typefaces differ by book). Press the matching button. The OCR read and glyph check are hints only: judge by eye.</p>",
            ref_strip(refs), "<div class='grid'>"]
    body += [card(r) for r in items]
    body.append(f"</div><script>{JS}</script>")
    (PACK / f"{name}.html").write_text("\n".join(body), encoding="utf-8")


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "-"


def main():
    PACK.mkdir(exist_ok=True)
    data, stats = {}, {}
    for b in BOOKS:
        rows = load(b)
        stats[b] = glyph_check(b, rows)
        stats[b]["pages"] = len({r["page"] for r in rows})
        stats[b]["aa_signs"] = len(rows)
        data[b] = rows
        print(b, json.dumps(stats[b]))
    allrows = [r for b in BOOKS for r in data[b]]

    # references per book
    rng = random.Random(7)
    refs = {}
    for b in BOOKS:
        fr = [r for r in data[b] if control(r) is not None and r["glyph"] in ("tall", "short")]
        rng.shuffle(fr)

        def asp(r):
            x = r["aa_box"]
            return (x[3] - x[1]) / max(x[2] - x[0], 1)

        refs[b] = {"tall": [r for r in fr if control(r) == 1 and r["glyph"] == "tall" and asp(r) >= 2.0][:6], "short": [r for r in fr if control(r) == 0 and r["glyph"] == "short" and asp(r) <= 1.8][:6]}

    # ----- plain nga ------------------------------------------------------------------------------------------------
    nga = [r for r in allrows if is_nga(r)]
    groups = collections.defaultdict(list)
    for r in nga:
        groups[group_of(r)].append(r)
    L = ["| context (aa sign shown as A) | book | found (OCR reading) | OCR tall / short | glyph tall / short / unsure / none | person confirmed |", "|---|---|---|---|---|---|"]
    index = []
    for g, lst in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        for b in BOOKS:
            sub = [r for r in lst if r["book"] == b]
            if not sub:
                continue
            ot, os_ = sum(r["ocr"] == TALL for r in sub), sum(r["ocr"] == SHORT for r in sub)
            gc = collections.Counter(r["glyph"] or "none" for r in sub)
            L.append(f"| {g.replace('A', '⟨aa⟩')} | {b} | {len(sub)} | {ot} / {os_} | {gc['tall']} / {gc['short']} / {gc['unsure']} / {gc['none']} | 0 |")
        pname = "nga_" + hashlib.sha1(g.encode()).hexdigest()[:6]
        dis = [r for r in lst if r["glyph"] in ("tall", "short") and r["glyph"] != r["ocr"]]
        rest = [r for r in lst if r not in dis]
        items = [r for r in (dis + rest) if r["aa_box"]][:150]
        page(pname, f"plain င: {g.replace('A', '⟨aa⟩')}", "Plain င (no virama/kinzi before it) + aa sign. Disagreements between the OCR and the glyph check come first.", items, refs)
        index.append((g, pname, len(lst), len(items)))
    (OUT / "counts-nga.md").write_text("\n".join(L), encoding="utf-8")

    # ----- exceptions to the modern rule (plain heads) ---------------------------------------------------------------
    dev_rows = ["| head+medials (+ေ) | book | found | rule | OCR tall / short | OCR deviates | OCR and glyph both deviate | example contexts (OCR text) |", "|---|---|---|---|---|---|---|---|"]
    dev_pages = []
    byctx = collections.defaultdict(list)
    for r in allrows:
        if r["kind"] == "plain" and r["head"] != "င":
            byctx[(r["head"] + r["medials"] + ("ေ" if r["e"] else ""), r["book"])].append(r)
    for (c, b), lst in sorted(byctx.items(), key=lambda kv: (kv[0][1], -len(kv[1]))):
        exp = lst[0]["expected"]
        dv = [r for r in lst if r["ocr"] != r["expected"]]
        both = [r for r in dv if r["glyph"] == r["ocr"]]
        if len(lst) < 5 and not both:
            continue
        ot = sum(r["ocr"] == TALL for r in lst)
        ex = " ".join(dict.fromkeys(r["ctx"] for r in both[:4]))
        dev_rows.append(f"| {c} | {b} | {len(lst)} | {exp} | {ot} / {len(lst) - ot} | {len(dv)} ({pct(len(dv), len(lst))}) | {len(both)} | {ex} |")
        if both:
            pname = "dev_" + hashlib.sha1((c + b).encode()).hexdigest()[:6]
            page(pname, f"{b}: {c} read {both[0]['ocr']} where the rule says {exp}", "Both the OCR and the glyph check say the printed form differs from the modern rule; many will be misreadings, so check by eye.",
                 [r for r in both if r["aa_box"]][:60], refs)
            dev_pages.append((c, b, pname, len(both), exp))
    (OUT / "deviations.md").write_text("\n".join(dev_rows), encoding="utf-8")

    # ----- index ------------------------------------------------------------------------------------------------------
    h = ["<!doctype html><meta charset=utf-8><title>nga review pack</title><style>" + CSS + "</style><body><h1>Plain င + aa sign in Burmese prose: review pack</h1>",
         "<p>Decisions are saved in this browser (localStorage); each page has a download button. OCR and glyph readings are hints; nobody has confirmed anything until you press a button.</p>",
         "<p><b>Glyph check accuracy (held-out control pages, per book):</b> " + html.escape(json.dumps({b: {k: stats[b][k] for k in ("heldout_accuracy", "accuracy_when_confident", "confident_fraction", "controls_tall", "controls_short")} for b in BOOKS}, ensure_ascii=False)) + "</p>",
         "<h2>Plain င</h2><table><tr><th>context (aa shown as A)</th><th>found</th><th>shown</th></tr>"]
    for g, pname, n, shown in index:
        h.append(f"<tr><td><a href='{pname}.html'>{html.escape(g.replace('A', '⟨aa⟩'))}</a></td><td>{n}</td><td>{shown}</td></tr>")
    h.append("</table><h2>Possible exceptions to the modern rule (OCR and glyph check agree on the unusual form)</h2><table><tr><th>context</th><th>book</th><th>rule</th><th>both deviate</th></tr>")
    for c, b, pname, n, exp in sorted(dev_pages, key=lambda x: -x[3]):
        h.append(f"<tr><td><a href='{pname}.html'>{html.escape(c)}</a></td><td>{b}</td><td>{exp}</td><td>{n}</td></tr>")
    h.append("</table>")
    if (OUT / "poetry-ngwe-taye/items.jsonl").exists():
        h.append("<h2>Poetry book (text layer)</h2><p><a href='poetry.html'>poetry.html</a> (run scripts/nga_poetry.py after this script)</p>")
    (PACK / "index.html").write_text("\n".join(h), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps({"glyph_classifier": stats, "nga_groups": {g: len(l) for g, l in groups.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written; pages:", len(index) + len(dev_pages))


if __name__ == "__main__":
    sys.exit(main())
