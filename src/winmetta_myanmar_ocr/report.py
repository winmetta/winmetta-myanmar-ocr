"""Score the OCR output and write a Markdown summary.

Character error rate (CER) = edit distance / length of the truth, over code points after removing
all whitespace (Burmese is written without word spaces, so spacing is not what we measure). Totals are
sums of edits over sums of lengths, not averages of per-image rates, so long lines count for more.

Three scores, because legacy fonts raise a question: what should the OCR output be?
  - vs Unicode truth: what a user wants. Legacy glyphs read by a Unicode model often come out in
    visual order (e.g. the vowel sign before its consonant), which counts as errors.
  - vs legacy truth: the text as typed in that font (Zawgyi or Win Innwa). Tells us how well the model
    sees the glyph shapes, ignoring the encoding.
  - Zawgyi output converted to Unicode: the model's output taken as Zawgyi and converted with the
    web app's converter, scored vs Unicode truth. The practical "OCR then convert" pipeline.
"""

import csv
import re
import unicodedata
from collections import defaultdict

from rapidfuzz.distance import Levenshtein

from .legacy import convert_batch
from .paths import RESULTS_DIR
from .run import load_manifest, load_results

SPACE = re.compile(r"[\s\u200b\u200c\u200d\ufeff]+")


def norm(text: str) -> str:
    return unicodedata.normalize("NFC", SPACE.sub("", text))


PUNCT = re.compile(r"[\u104a\u104b.,;:!?'\"`()\[\]{}\-\u2018\u2019\u201c\u201d#*|/\\_~^<>=+&%$@]")


def norm_nopunct(text: str) -> str:
    return PUNCT.sub("", norm(text))


def _score(output: str, truth: str, f=norm) -> tuple[int, int]:
    a, b = f(output), f(truth)
    return Levenshtein.distance(a, b), len(b)


HOW_TO_READ = """\
## How to read this

### What CER is

**CER** is the character error rate: the fewest single-character fixes (insert, delete or replace one
Unicode code point, the Levenshtein edit distance) that turn the OCR output into the correct text, divided
by the length of the correct text. Truth of 100 characters and 6 edits is a 6% CER. Lower is better, 0% is
a perfect read, and above 100% is possible when a model adds a lot of junk.

- Whitespace and zero-width characters are removed from both sides first: Burmese has no word spaces, so
  spacing is not what is measured.
- A table cell is total edits over total truth characters for its group of images, not an average of
  per-image rates, so long lines count for more.
- It counts code points, not syllables. One wrong Burmese syllable is often 2-3 code points, so a 10% CER
  does not mean 1 syllable in 10 is wrong.

### The tables

- **Columns** are the six models: `best`, `fast` and `std` are the three Tesseract repositories
  (tessdata_best, tessdata_fast, tessdata), and `mya` and `script/Myanmar` are the two files in each. The
  **bold** value is the lowest in its row; ties are all bold.
- **Rows** are groups of images. `unicode`, `zawgyi` and `win-innwa` are synthetic pages drawn in fonts of
  that kind. `real-zawgyi` is real lines cut from a Zawgyi PDF with automatic truth. `real-scan-pali` is lines from scanned Pali pages whose truth is the matching
  Tipitaka text found by alignment (automatic, with punctuation and line-edge differences, so use the
  punctuation-ignored table). `real-scan` pages appear only after a person has corrected their draft text
  (see `just real-status`). `kbrl-scan-pali` and
  `computer-edition-pali` are lines from the KBRL pilot (`scripts/kbrl_pilot.py`): the scanned print edition and the
  clean computer edition, with automatic truth. Only lines where `best:mya` read at least 70% like the Tipitaka text
  were kept, so these two rows favour that model. `line` and `paragraph` are the
  image kinds, `clean` and `scan` the variants (`scan` adds blur, skew, noise and JPEG).
  A line image is read with `--psm 7`, and again with `--psm 13` if that returns almost nothing. Line figures
  from before 2026-12-22 had no second read and are not comparable.
- **A cell** is the CER in % for that model on that group.

Sections, in order:

1. *By font kind*: the headline ranking.
2. *Punctuation ignored*: the same without the Burmese section marks and ASCII punctuation. Tesseract often
   misreads these, so the gap to table 1 is the punctuation errors.
3. *By font kind and image kind*: lines against paragraphs, clean against scan. Paragraph rows rest on few
   paragraphs and are noisy.
4. *By genre*: `prose` is Win Metta's Burmese posts, `pali` is the Tipitaka in Myanmar script.
5. *CER vs Zawgyi truth*: scored against the text as typed in the Zawgyi font. A value far above the Unicode
   score means the model already writes Unicode order for Zawgyi glyphs.
6. *Zawgyi output converted to Unicode*: what happens if the output is treated as Zawgyi and converted. A
   value far above table 1 means do not do that.
7. *By font*: one row per font, to find fonts that are much harder.
8. *Speed*: mean seconds per image on one thread.

### Reading it sensibly

- Compare models within a row. Differences of 0.1-0.5 points are noise; consistent gaps across rows, such as
  `script/Myanmar` about 1 point behind `best:mya`, mean something.
- Rough feel for a reader: about 5% needs a quick proofread, about 10% is usable with careful proofreading,
  25% or more is close to retyping.
- Synthetic rows are drawn pages and the real rows come from a few clean books, so the numbers rank the models
  against each other; they are not the accuracy to expect on an arbitrary book scan.
"""


def build() -> str:
    manifest = {m["image_id"]: m for m in load_manifest()}
    results = [r for r in load_results() if r["image_id"] in manifest]
    if not results:
        raise SystemExit("no OCR results yet; run `run` first")

    # Zawgyi outputs converted to Unicode, in one batch.
    zaw = [r for r in results if manifest[r["image_id"]]["font_kind"] == "zawgyi"]
    conv = convert_batch([r["output"] for r in zaw], "zawgyi", "unicode") if zaw else []
    converted = {(r["image_id"], r["model"]): c["text"] for r, c in zip(zaw, conv, strict=True)}

    rows = []
    for r in results:
        m = manifest[r["image_id"]]
        e_u, n_u = _score(r["output"], m["truth_unicode"])
        e_l, n_l = _score(r["output"], m["truth_legacy"]) if m["truth_legacy"] else (None, None)
        e_c, n_c = _score(converted[(r["image_id"], r["model"])], m["truth_unicode"]) if (r["image_id"], r["model"]) in converted else (None, None)
        e_p, n_p = _score(r["output"], m["truth_unicode"], norm_nopunct)
        rows.append({**{k: m[k] for k in ("image_id", "kind", "genre", "font", "font_kind", "variant")}, "model": r["model"], "secs": r["secs"],
                     "e_u": e_u, "n_u": n_u, "e_l": e_l, "n_l": n_l, "e_c": e_c, "n_c": n_c, "e_p": e_p, "n_p": n_p})

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with (RESULTS_DIR / "scores.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def agg(keys: tuple[str, ...], e: str, n: str):
        acc = defaultdict(lambda: [0, 0, 0.0, 0])
        for r in rows:
            if r[e] is None:
                continue
            a = acc[tuple(r[k] for k in keys)]
            a[0] += r[e]; a[1] += r[n]; a[2] += r["secs"]; a[3] += 1
        return acc

    models = sorted({r["model"] for r in rows})
    out = ["# Tesseract Burmese models: benchmark results", "",
           f"{len(manifest)} images in the manifest, {len(results)} OCR runs scored. CER is % (lower is better).", "",
           HOW_TO_READ]

    def table(title: str, row_keys: tuple[str, ...], e: str, n: str, note: str = "") -> None:
        acc = agg(("model",) + row_keys, e, n)
        groups = sorted({k[1:] for k in acc})
        out.extend([f"## {title}", note, "", "| " + " | ".join(row_keys) + " | " + " | ".join(models) + " |",
                    "|" + "---|" * (len(row_keys) + len(models))])
        for g in groups:
            cells = []
            for mo in models:
                a = acc.get((mo,) + g)
                cells.append(f"{100 * a[0] / a[1]:.1f}" if a and a[1] else "-")
            best = min((float(c) for c in cells if c != "-"), default=None)
            cells = [f"**{c}**" if best is not None and c != "-" and float(c) == best else c for c in cells]
            out.append("| " + " | ".join(g) + " | " + " | ".join(cells) + " |")
        out.append("")

    table("CER vs Unicode truth, by font kind", ("font_kind",), "e_u", "n_u")
    table("CER vs Unicode truth, punctuation ignored (၊ ။ and ASCII punctuation)", ("font_kind", "kind", "variant"), "e_p", "n_p",
          "Tesseract often misreads the Burmese section marks, so this shows the letters alone.")
    table("CER vs Unicode truth, by font kind and image kind", ("font_kind", "kind", "variant"), "e_u", "n_u")
    table("CER vs Unicode truth, by genre", ("genre", "font_kind"), "e_u", "n_u", "Prose = Win Metta Burmese posts; pali = Tipitaka in Myanmar script.")
    zaw_rows = [r for r in rows if r["font_kind"] == "zawgyi"]
    saved, rows[:] = list(rows), zaw_rows  # the legacy-truth table is only meaningful for Zawgyi
    table("CER vs Zawgyi truth (the text as typed in the Zawgyi font)", ("font_kind",), "e_l", "n_l",
          "Not shown for Win Innwa: its truth is Latin keystrokes, which no Burmese-reading model outputs.")
    rows[:] = saved
    table("Zawgyi: output converted to Unicode, CER vs Unicode truth", ("font_kind", "kind"), "e_c", "n_c", "Treats the OCR output as Zawgyi and converts it.")
    table("CER vs Unicode truth, by font", ("font_kind", "font"), "e_u", "n_u")

    speed = agg(("model",), "e_u", "n_u")
    out.extend(["## Speed", "", "| model | runs | mean s per image (one thread) |", "|---|---|---|"])
    for mo in models:
        a = speed[(mo,)]
        out.append(f"| {mo} | {a[3]} | {a[2] / a[3]:.2f} |")
    out.append("")
    text = "\n".join(out)
    (RESULTS_DIR / "summary.md").write_text(text, encoding="utf-8")
    return text
