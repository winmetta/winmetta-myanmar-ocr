"""Test third-party claims (a Gemini compare-and-correct table) against the print: writes data/aa-evidence/hypotheses.md
and pack/hypotheses.html. Claims are hypotheses, never evidence. Run after `just aa-pack`."""

import html
import json

from winmetta_myanmar_ocr.aa_evidence import OUT

S = json.load(open(OUT / "summary.json", encoding="utf-8"))["contexts"]
D = json.load(open(OUT / "dict-contexts.json", encoding="utf-8"))
IDX = {(i["ctx"], i["e"]): i["name"] for i in json.load(open(OUT / "context-index.json", encoding="utf-8"))}
# (claimed form, context key, with ေ, claimed sign: tall|short)
CLAIMS = [
    ("ငါ", "plain:င", False, "tall"), ("ငေါ", "plain:င", True, "tall"),
    ("ဓာ", "plain:ဓ", False, "short"), ("ဓော", "plain:ဓ", True, "short"),
    ("ဒ္ဓါ", "stack:ဒ္ဓ", False, "tall"), ("ဒ္ဓေါ", "stack:ဒ္ဓ", True, "tall"), ("ဒ္ဓော (the alternative it raises)", "stack:ဒ္ဓ", True, "short"),
    ("န္ဓာ", "stack:န္ဓ", False, "short"), ("န္ဓော", "stack:န္ဓ", True, "short"),
    ("မ္ဓာ", "stack:မ္ဓ", False, "short"), ("ယ္ဓာ", "stack:ယ္ဓ", False, "short"), ("ရ္ဓာ", "stack:ရ္ဓ", False, "short"),
    ("ဂ္ဂါ", "stack:ဂ္ဂ", False, "tall"), ("ဂ္ဂေါ", "stack:ဂ္ဂ", True, "tall"),
]


def tot(c, k):
    return sum(f.get(k, 0) for f in c.values())


def main():
    rows = []
    for form, ctx, e, claim in CLAIMS:
        key = ctx + ("+ေ" if e else "")
        c = S.get(key, {})
        ot, os_ = tot(c, "call_tall"), tot(c, "call_short")
        gt, gs = tot(c, "glyph_tall"), tot(c, "glyph_short")
        vt, vs = tot(c, "cst_tall"), tot(c, "cst_short")
        d = D["prose"].get(key, {"tall": 0, "short": 0})
        n = ot + os_
        if n < 10:
            verdict = "not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts)"
        else:
            share = (ot if claim == "tall" else os_) / n
            verdict = ("SUPPORTED by print" if share >= 0.95 else "CONTRADICTED by print" if share <= 0.05 else "MIXED in print") + f" ({100 * share:.0f}% read {claim}, n={n})"
        rows.append((form, claim, key, ot, os_, gt, gs, vt, vs, d["tall"], d["short"], verdict, IDX.get((ctx, e))))
    md = ["| claim | claimed sign | print OCR tall / short | glyph tall / short | VRI tall / short | dictionary prose tall / short | verdict |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r[0]} | {r[1]} | {r[3]} / {r[4]} | {r[5]} / {r[6]} | {r[7]} / {r[8]} | {r[9]} / {r[10]} | {r[11]} |")
    (OUT / "hypotheses.md").write_text("\n".join(md), encoding="utf-8")
    h = ["<!doctype html><meta charset=utf-8><title>Hypotheses</title><style>body{font-family:system-ui;margin:16px}table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:4px 8px}</style>",
         "<h1>Claims from a third-party model (Gemini), tested against the print</h1><p>These are hypotheses, not evidence. Counts are Tesseract's reading and a glyph check; no person has confirmed them. Click the context to review the examples by eye.</p><table>",
         "<tr><th>claim</th><th>claimed</th><th>print OCR T/S</th><th>glyph T/S</th><th>VRI T/S</th><th>dictionary prose T/S</th><th>verdict</th><th>review</th></tr>"]
    for r in rows:
        link = f"<a href='{r[12]}.html'>{html.escape(r[2])}</a>" if r[12] else "no page"
        h.append(f"<tr><td>{html.escape(r[0])}</td><td>{r[1]}</td><td>{r[3]} / {r[4]}</td><td>{r[5]} / {r[6]}</td><td>{r[7]} / {r[8]}</td><td>{r[9]} / {r[10]}</td><td>{html.escape(r[11])}</td><td>{link}</td></tr>")
    h.append("</table>")
    (OUT / "pack" / "hypotheses.html").write_text("\n".join(h), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
