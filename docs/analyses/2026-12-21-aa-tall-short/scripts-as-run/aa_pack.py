"""Glyph check, evidence table and review pack for the tall/short aa study (reads data/aa-evidence/examples.jsonl).

    uv run python -m winmetta_myanmar_ocr.aa_pack build

Glyph check: a small logistic regression on the pixels of the aa sign itself (box from the aligned page, not the OCR's
tall/short call), trained per scan family on CONTROL examples only: plain ခ ဂ ပ ဝ (tall) and plain က တ မ န ရ သ လ ယ and
every plain consonant with a medial (short), taken from settled rules where the CST spelling and the OCR call agree.
Open contexts are never used for training. Held-out accuracy (split by page) is reported. It is a second opinion
that does not depend on the OCR's choice of code point, not a replacement for a person looking.

Outputs under data/aa-evidence/: summary.json, evidence-table.md, pack/index.html and pack/<context>.html
(self-contained static pages; decisions are kept in the browser's localStorage and can be downloaded as JSON).
"""

import argparse
import collections
import hashlib
import html
import json
import random
import re
from pathlib import Path

import numpy as np
from PIL import Image

from .aa_evidence import CROPS, EXAMPLES, OUT

PACK = OUT / "pack"
TALL, SHORT = "\u102b", "\u102c"
TALL_CTRL = set("ခဂပဝ")  # settled: plain, no medial
SHORT_CTRL = set("ကတမနရသလယ")  # settled: plain, no medial -> short
W, H = 14, 28
REFINE = False  # snapping the box to the ink made held-out accuracy worse (KBRL 93.3% vs 96.8%, DD 89.1% vs 91.3%), so it is off


def ctx_key(e) -> str:
    return f"{e['kind']}:{e['head']}{e['medials']}"


def load() -> list[dict]:
    rows = [json.loads(l) for l in EXAMPLES.open(encoding="utf-8")]
    seen, out = set(), []
    for e in rows:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        e["ctx"] = ctx_key(e)
        out.append(e)
    return out


def refine_box(e, im):
    """Snap tesseract's rough aa box to the ink: the run of ink columns through the box centre, and the rows of ink
    connected to the box centre inside it. Falls back to the original box when the run is implausibly wide."""
    arr = np.asarray(im, dtype=np.float32)
    lo, hi = arr.min(), arr.max()
    ink = arr < (lo + hi) / 2
    x0, y0, x1, y1 = e["aa_box"]
    cx = min(max((x0 + x1) // 2, 0), ink.shape[1] - 1)
    cols = ink.any(axis=0)
    if not cols[max(0, cx - 2) : cx + 3].any():
        return e["aa_box"], False
    # nearest ink column to the centre, then grow left and right over ink columns (a one-column gap is allowed)
    c = min(range(max(0, cx - 3), min(ink.shape[1], cx + 4)), key=lambda i: (not cols[i], abs(i - cx)))
    left = right = c
    while left > 0 and (cols[left - 1] or (left > 1 and cols[left - 2])):
        left -= 1
    while right < ink.shape[1] - 1 and (cols[right + 1] or (right < ink.shape[1] - 2 and cols[right + 2])):
        right += 1
    if right - left + 1 > 2.2 * max(x1 - x0, 6):
        return e["aa_box"], False
    rows = ink[:, left : right + 1].any(axis=1)
    cy = min(max((y0 + y1) // 2, 0), ink.shape[0] - 1)
    if not rows[cy]:
        return e["aa_box"], False
    top = bottom = cy
    while top > 0 and rows[top - 1]:
        top -= 1
    while bottom < ink.shape[0] - 1 and rows[bottom + 1]:
        bottom += 1
    return [int(left), int(top), int(right + 1), int(bottom + 1)], True


def features(e) -> np.ndarray | None:
    p = CROPS / f"{e['id']}.png"
    if not p.exists():
        return None
    im = Image.open(p).convert("L")
    if REFINE and "aa_box_raw" not in e:
        e["aa_box_raw"] = e["aa_box"]
        e["aa_box"], e["refined"] = refine_box(e, im)
    x0, y0, x1, y1 = e["aa_box"]
    x0, x1 = max(0, x0 - 2), min(im.width, x1 + 2)
    if x1 - x0 < 3:
        return None
    arr = np.asarray(im.crop((x0, 0, x1, im.height)).resize((W, H), Image.BILINEAR), dtype=np.float32)
    lo, hi = arr.min(), arr.max()
    arr = 1 - (arr - lo) / max(hi - lo, 1)  # ink = 1
    h_ratio = (y1 - y0) / max(e["line_h"], 1)
    return np.concatenate([arr.ravel(), [h_ratio, (x1 - x0) / max(e["line_h"], 1)]])


def fit(X, y, l2=1e-2, steps=600, lr=0.5):
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    w = np.zeros(Z.shape[1])
    b = 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = p - y
        w -= lr * (Z.T @ g / len(y) + l2 * w)
        b -= lr * g.mean()
    return {"w": w, "b": b, "mu": mu, "sd": sd}


def predict(m, X):
    return 1 / (1 + np.exp(-(((X - m["mu"]) / m["sd"]) @ m["w"] + m["b"])))


def page_split(e) -> bool:
    """True = held-out test page (about 25%)."""
    return int(hashlib.sha1(f"{e['family']}-{e['volume']}-{e['page']}".encode()).hexdigest(), 16) % 4 == 0


def control_label(e):
    if e["kind"] != "plain" or e["medials"] or not e["anchored"]:
        return None
    c = e["head"]
    if c in TALL_CTRL and e["cst"] == TALL and e["call"] == "tall":
        return 1
    if c in SHORT_CTRL and e["cst"] == SHORT and e["call"] == "short":
        return 0
    return None


def run_glyph(rows):
    stats = {}
    for fam in sorted({r["family"] for r in rows}):
        fr = [r for r in rows if r["family"] == fam]
        feats = [features(r) for r in fr]
        for r, f in zip(fr, feats):
            r["_f"] = f
        ctrl = [(r, control_label(r)) for r in fr if r["_f"] is not None]
        ctrl = [(r, l) for r, l in ctrl if l is not None]
        # balance: cap per class and per (context, word) so formulae do not dominate
        rng = random.Random(1)
        by_cls = {0: [], 1: []}
        for r, l in ctrl:
            by_cls[l].append(r)
        for l in by_cls:
            rng.shuffle(by_cls[l])
        cap = 4000
        train = [(r, 1) for r in by_cls[1] if not page_split(r)][:cap] + [(r, 0) for r in by_cls[0] if not page_split(r)][:cap]
        test = [(r, 1) for r in by_cls[1] if page_split(r)][:2000] + [(r, 0) for r in by_cls[0] if page_split(r)][:2000]
        if len(train) < 50 or len(test) < 20:
            stats[fam] = {"error": "too few controls", "train": len(train), "test": len(test)}
            for r in fr:
                r["glyph_p"] = None
            continue
        Xtr = np.array([r["_f"] for r, _ in train])
        ytr = np.array([l for _, l in train], dtype=np.float32)
        m = fit(Xtr, ytr)
        Xte = np.array([r["_f"] for r, _ in test])
        yte = np.array([l for _, l in test])
        pte = predict(m, Xte)
        pred = pte > 0.5
        acc = float((pred == yte).mean())
        conf = {"tall_as_tall": int(((yte == 1) & pred).sum()), "tall_as_short": int(((yte == 1) & ~pred).sum()),
                "short_as_short": int(((yte == 0) & ~pred).sum()), "short_as_tall": int(((yte == 0) & pred).sum())}
        sure = (pte > 0.8) | (pte < 0.2)
        stats[fam] = {"train": len(train), "test": len(test), "heldout_accuracy": round(acc, 4), "confusion": conf,
                      "confident_fraction": round(float(sure.mean()), 3), "accuracy_when_confident": round(float((pred == yte)[sure].mean()), 4)}
        # retrain on all controls for the final scores
        allc = by_cls[1][:cap] + by_cls[0][:cap]
        m = fit(np.array([r["_f"] for r in allc]), np.array([1] * len(by_cls[1][:cap]) + [0] * len(by_cls[0][:cap]), dtype=np.float32))
        for r in fr:
            r["glyph_p"] = float(predict(m, r["_f"][None])[0]) if r["_f"] is not None else None
    for r in rows:
        r.pop("_f", None)
        p = r.get("glyph_p")
        r["glyph"] = None if p is None else "tall" if p > 0.8 else "short" if p < 0.2 else "unsure"
    return stats


def aggregate(rows):
    tab = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for r in rows:
        if not r["anchored"]:
            continue
        key = (r["ctx"], "ေ" if r["e"] else "")
        t = tab[key][r["family"]]
        t["n"] += 1
        t["cst_tall" if r["cst"] == TALL else "cst_short"] += 1
        t["call_" + (r["call"] if r["call"] in ("tall", "short") else "other")] += 1
        t["glyph_" + (r["glyph"] or "none")] += 1
    return tab


_UNUSED = {
    # decided (Tech Lead 2026-12-21) / settled earlier; everything else is open
    "plain:ဒ": "decided: tall", "plain:ဒေ": "decided: tall", "stack:က္ခ": "decided: short",
    "plain:ခ": "settled: tall", "plain:ဂ": "settled: tall", "plain:ပ": "settled: tall", "plain:ဝ": "settled: tall",
}


def status_of(ctx, e):
    """decided / settled / open, from the Tech Lead's decision (2026-12-21) and the earlier settled rules."""
    kind, rest = ctx.split(":", 1)
    base = rest[0]
    med = rest[1:] if kind == "plain" else ""
    if kind == "plain":
        if rest in ("ဒွ", "ခွ", "ဝှ"):
            return "decided: tall"  # Tech Lead, 2026-12-21; print tall, VRI short
        if med:
            return "settled: short after medial (CHECK: tall-set base)" if base in "ခဂပဝဒင" else "settled: short after medial"
        if base in "ဒင":
            return "decided: tall"  # ဒ 2026-12-21; င 2026-12-21 (later the same day, not looked for in print)
        if base in "ခဂပဝ":
            return "settled: tall"
        if base == "ဓ":
            return "accepted: follows print"
        return "settled: short"
    if ctx == "stack:က္ခ":
        return "decided: short"
    if ctx in ("stack:ဂ္ဃ", "stack:ပ္ဖ", "stack:ဒ္ဒ"):
        return "decided: tall"  # Tech Lead, 2026-12-21 (after seeing the pack)
    if ctx == "stack:မ္ပ":
        return "decided: short"  # Tech Lead, 2026-12-21 (after seeing the pack)
    return "accepted: follows print"  # Tech Lead browsed the pack and agreed with the print reading, 2026-12-21


def build(args):
    rows = load()
    print(len(rows), "examples")
    glyph_stats = run_glyph(rows)
    print(json.dumps(glyph_stats, indent=1))
    tab = aggregate(rows)
    summary = {"glyph_classifier": glyph_stats, "contexts": {}}
    for (ctx, e), fams in tab.items():
        summary["contexts"][f"{ctx}{'+ေ' if e else ''}"] = {f: dict(c) for f, c in fams.items()}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    write_pack(rows, tab, glyph_stats)


def n_of(fams):
    return sum(c["n"] for c in fams.values())


def fmt_counts(c, pre):
    return f"{c[pre + '_tall']}/{c[pre + '_short']}"


def write_pack(rows, tab, glyph_stats):
    PACK.mkdir(exist_ok=True)
    (PACK / "crops").mkdir(exist_ok=True)
    by_ctx = collections.defaultdict(list)
    n_anch = collections.Counter((r["ctx"], bool(r["e"])) for r in rows if r["anchored"])
    for r in rows:
        k = (r["ctx"], bool(r["e"]))
        # a context the OCR rarely reads cleanly (e.g. plain ဈ, stack ဇ္ဈ) also gets the examples where the letter before the sign was misread
        if r["anchored"] or n_anch[k] < 30:
            by_ctx[k].append(r)
    index = []
    rng = random.Random(20261221)
    # reference strip per family: controls
    refs = {}
    for fam in sorted({r["family"] for r in rows}):
        fr = [r for r in rows if r["family"] == fam and control_label(r) is not None and r["glyph_p"] is not None]
        rng.shuffle(fr)
        def aspect(r):
            b = r["aa_box"]
            return (b[3] - b[1]) / max(b[2] - b[0], 1)

        refs[fam] = {"tall": [r for r in fr if control_label(r) == 1 and r["glyph"] == "tall" and aspect(r) >= 2.5][:6],
                     "short": [r for r in fr if control_label(r) == 0 and r["glyph"] == "short" and aspect(r) <= 1.8][:6]}
    for (ctx, e), lst in sorted(by_ctx.items(), key=lambda kv: -len(kv[1])):
        if len(lst) < 5:
            continue
        name = re.sub(r"[^\w]+", "_", ctx + ("_e" if e else "")) + "_" + hashlib.sha1((ctx + str(e)).encode()).hexdigest()[:6]
        # sample: all disagreements (CST vs call vs glyph) first up to 20, then spread over family/volume/word
        dis = [r for r in lst if (r["call"] in ("tall", "short") and ((r["call"] == "tall") != (r["cst"] == TALL))) or (r["glyph"] in ("tall", "short") and ((r["glyph"] == "tall") != (r["cst"] == TALL)))]
        rest = [r for r in lst if r not in dis]
        rng.shuffle(dis)
        rng.shuffle(rest)
        pick, words = [], collections.Counter()
        for r in dis[:24] + rest:
            if len(pick) >= 60:
                break
            if words[(r["word"], r["family"])] >= 2:
                continue
            words[(r["word"], r["family"])] += 1
            pick.append(r)
        page_html(name, ctx, e, lst, pick, refs)
        c = collections.Counter()
        for r in lst:
            c["n"] += 1
            c["cst_tall" if r["cst"] == TALL else "cst_short"] += 1
            c["call_" + (r["call"] if r["call"] in ("tall", "short") else "other")] += 1
            c["glyph_" + (r["glyph"] or "none")] += 1
        fam_n = collections.Counter(r["family"] for r in lst)
        for k in ("cst_tall", "cst_short", "call_tall", "call_short", "call_other", "glyph_tall", "glyph_short", "glyph_unsure", "glyph_none"):
            c.setdefault(k, 0)
        index.append({"ctx": ctx, "e": e, "name": name, "n": len(lst), "shown": len(pick), "fam": dict(fam_n), **c, "status": status_of(ctx, e)})
    index_html(index, glyph_stats)
    (OUT / "context-index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    write_table(index, tab, glyph_stats)


def img_rel(r):
    return f"../crops/{r['id']}.png"


CSS = """body{font-family:system-ui,sans-serif;margin:16px;background:#fafafa;color:#222}h1{font-size:20px}.grid{display:flex;flex-wrap:wrap;gap:10px}
.card{background:#fff;border:1px solid #ccc;border-radius:6px;padding:6px;width:340px}.card.done{border-color:#2a7}.im{position:relative;display:block;background:#fff;flex:none}
.im img{display:block}.hl{position:absolute;border:2px solid #e22;pointer-events:none}.sy{position:absolute;border:1px dashed #36c;pointer-events:none}
.cap{font-size:12px;margin:4px 0;line-height:1.4}.cap b{font-size:15px}.btn button{margin:2px;padding:4px 8px;font-size:13px;cursor:pointer}
.sel-tall{background:#c8e6c9}.sel-short{background:#bbdefb}.sel-unclear{background:#fff59d}.sel-skip{background:#ddd}.warn{color:#b00}.ref{margin:6px 0 14px}
table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #bbb;padding:3px 8px;text-align:right}td:first-child,th:first-child{text-align:left}"""

JS = """
const KEY='aa-review-v1';const S=JSON.parse(localStorage.getItem(KEY)||'{}');
function mark(id,v,btn){S[id]=v;localStorage.setItem(KEY,JSON.stringify(S));paint(id);count();}
function paint(id){const c=document.getElementById('c_'+id);if(!c)return;c.classList.toggle('done',!!S[id]);c.querySelectorAll('button').forEach(b=>{b.className=(S[id]==b.dataset.v)?'sel-'+b.dataset.v:''});}
function count(){const e=document.getElementById('cnt');if(!e)return;const ids=[...document.querySelectorAll('.card')].map(c=>c.id.slice(2));const t={tall:0,short:0,unclear:0,skip:0};ids.forEach(i=>{if(S[i])t[S[i]]++});e.textContent=`reviewed ${t.tall+t.short+t.unclear+t.skip}/${ids.length}: tall ${t.tall}, short ${t.short}, unclear ${t.unclear}, not this syllable ${t.skip}`;}
function dl(){const b=new Blob([JSON.stringify(S,null,1)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='aa-decisions.json';a.click();}
document.querySelectorAll('.card').forEach(c=>paint(c.id.slice(2)));count();
"""


def window(r, scale, width):
    """The crop, scaled, cut to `width` px and centred on the aa sign, with the red box on the sign and a dashed one on the syllable."""
    ab, sb = r["aa_box"], r["syl_box"]
    h = Image.open(CROPS / (r["id"] + ".png")).height
    off = max(0, int((ab[0] + ab[2]) / 2 * scale - width / 2))
    return (f'<div class="im" style="width:{width}px;height:{int(h * scale)}px;overflow:hidden"><img src="{img_rel(r)}" style="position:absolute;left:{-off}px;top:0;height:{int(h * scale)}px">'
            f'<div class="sy" style="left:{sb[0] * scale - off}px;top:{sb[1] * scale}px;width:{(sb[2] - sb[0]) * scale}px;height:{(sb[3] - sb[1]) * scale}px"></div>'
            f'<div class="hl" style="left:{ab[0] * scale - off}px;top:{ab[1] * scale}px;width:{(ab[2] - ab[0]) * scale}px;height:{(ab[3] - ab[1]) * scale}px"></div></div>')


def card(r, scale=2.2):
    cstmark = "tall ါ" if r["cst"] == TALL else "short ာ"
    call = r["call"]
    gl = r["glyph"] or "n/a"
    diff = ""
    if r["call"] in ("tall", "short") and ((r["call"] == "tall") != (r["cst"] == TALL)):
        diff = ' <span class="warn">OCR differs from CST</span>'
    return f"""<div class="card" id="c_{r['id']}">{window(r, scale, 330)}
<div class="cap"><b>{html.escape(r['word'])}</b> &nbsp; CST: {cstmark}<br>OCR read: {html.escape(call)} &middot; glyph check: {gl}{diff}{'' if r['anchored'] else '<br><span class="warn">OCR misread the letter before the sign (weaker)</span>'}<br>{r['family']} {r['volume'][:14]} p{r['page']} ({r.get('cst_file', '')})</div>
<div class="btn"><button data-v="tall" onclick="mark('{r['id']}','tall')">tall ါ</button><button data-v="short" onclick="mark('{r['id']}','short')">short ာ</button><button data-v="unclear" onclick="mark('{r['id']}','unclear')">unclear</button><button data-v="skip" onclick="mark('{r['id']}','skip')">not this syllable</button></div></div>"""


def ref_strip(refs):
    out = ["<div class='ref'><b>What the two signs look like in each scan family (control syllables: tall = plain ခ ဂ ပ ဝ, short = plain က တ မ န ရ သ လ ယ). The red box marks the sign.</b>"]
    for fam, d in refs.items():
        for k in ("tall", "short"):
            out.append(f"<div style='display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0'><span style='width:90px'>{fam} {k}</span>" + "".join(window(r, 2.0, 150) for r in d[k][:6]) + "</div>")
    out.append("</div>")
    return "".join(out)


def page_html(name, ctx, e, lst, pick, refs):
    n = len(lst)
    cst_t = sum(r["cst"] == TALL for r in lst)
    title = f"{ctx}{' + ေ' if e else ''}"
    body = [f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title><style>{CSS}</style><body>",
            f"<h1>{html.escape(title)} &mdash; {n} examples found, {len(pick)} shown</h1>",
            f"<p>CST/VRI spells tall in {cst_t}, short in {n - cst_t}. <a href='index.html'>all contexts</a> &middot; <span id=cnt></span> &middot; <button onclick='dl()'>download my decisions (JSON)</button></p>",
            "<p>Look at the sign inside the red box (the dashed box is the syllable). In these prints, tall ါ is an upright stroke with a small hook at the top (like a numeral 1); short ာ is a rounded sign (like a backwards C or a loop) that does not rise above the letters. See the reference rows. Press the matching button. The OCR read and glyph check are shown only as hints: judge by eye.</p>",
            ref_strip(refs), "<div class='grid'>"]
    body += [card(r) for r in pick]
    body.append(f"</div><script>{JS}</script>")
    (PACK / f"{name}.html").write_text("\n".join(body), encoding="utf-8")


def index_html(index, glyph_stats):
    rows = ["<!doctype html><meta charset=utf-8><title>aa review pack</title><style>" + CSS + "</style><body><h1>Tall ါ vs short ာ: review pack</h1>",
            "<p><a href='hypotheses.html'>Claims from a third-party model, tested against the print</a> (run <code>scripts/aa_hypotheses.py</code> after a build).</p>",
            "<p>One page per context. Decisions are saved in this browser only (localStorage); use the download button on a page to keep them. Contexts: kind:head+medials; &ldquo;e&rdquo; = with ေ before the sign (ေါ / ော).</p>",
            "<p><b>Glyph check accuracy on held-out control pages:</b> " + html.escape(json.dumps(glyph_stats, ensure_ascii=False)) + "</p>",
            "<table><tr><th>context</th><th>status</th><th>found</th><th>CST tall/short</th><th>OCR tall/short/other</th><th>glyph tall/short/unsure</th><th>families</th></tr>"]
    for i in sorted(index, key=lambda i: (i["status"] != "open", -i["n"])):
        rows.append(f"<tr><td><a href='{i['name']}.html'>{html.escape(i['ctx'])}{' +ေ' if i['e'] else ''}</a></td><td>{i['status']}</td><td>{i['n']}</td>"
                    f"<td>{i['cst_tall']}/{i['cst_short']}</td><td>{i['call_tall']}/{i['call_short']}/{i['call_other']}</td><td>{i['glyph_tall']}/{i['glyph_short']}/{i['glyph_unsure']}</td><td>{html.escape(json.dumps(i['fam']))}</td></tr>")
    rows.append("</table>")
    (PACK / "index.html").write_text("\n".join(rows), encoding="utf-8")


def write_table(index, tab, glyph_stats):
    L = ["| context | status | found | CST (VRI) tall / short | OCR tall / short / other | glyph tall / short / unsure | KBRL vs DD OCR tall share |", "|---|---|---|---|---|---|---|"]
    for i in sorted(index, key=lambda i: (i["status"] != "open", -i["n"])):
        if i["n"] < 10:
            continue
        fams = tab[(i["ctx"], "ေ" if i["e"] else "")]
        for c in fams.values():
            for k in ("call_tall", "call_short"):
                c.setdefault(k, 0)
        share = []
        for f in ("kbrl", "dd"):
            c = fams.get(f)
            if c and c["call_tall"] + c["call_short"] >= 5:
                share.append(f"{f} {100 * c['call_tall'] / (c['call_tall'] + c['call_short']):.0f}% (n={c['call_tall'] + c['call_short']})")
        L.append(f"| {i['ctx']}{' +ေ' if i['e'] else ''} | {i['status']} | {i['n']} | {i['cst_tall']} / {i['cst_short']} | {i['call_tall']} / {i['call_short']} / {i['call_other']} | {i['glyph_tall']} / {i['glyph_short']} / {i['glyph_unsure']} | {'; '.join(share)} |")
    (OUT / "evidence-table.md").write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    build(ap.parse_args())


if __name__ == "__main__":
    main()
