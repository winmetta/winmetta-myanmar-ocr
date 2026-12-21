# Analysis 2026-12-21: tall ါ (U+102B) vs short ာ (U+102C) in the printed Pali Tipiṭaka

Done 2026-12-21 for the Tech Lead. It supplied print evidence for the aa-sign spelling rules that other Win Metta repos use
(winmetta/mlr#20, winmetta/agent-skills#41, winmetta/winmetta-pali-script#4, the `winmetta-vri-aa-fix` tool).
Read [REPORT.md](REPORT.md) for the findings; this file says why and how, so the work can be repeated or extended.

## Why

VRI/CST (the Myanmar-script Tipiṭaka text) and the printed Sixth Synod edition spell the aa sign differently in several contexts, and no published
rule covers Pali stacks. The question was which sign the **print** uses in each context, so the rules can follow it.
The Tech Lead decided several rules before and after seeing the evidence (listed in REPORT.md §2, §4, §12).

## How (in order)

1. **Probe** (`just aa-probe`): for each of 79 scan PDFs (KBRL Sixth Synod `0000NN.pdf`, DhammaDownload 2010), OCR six pages and score
   them against every CST root-text file to learn which files the volume holds. Result: `evidence-data/volmap.json`.
2. **Collect** (`just aa-collect --pages 30`, then `--pages 35 --tag pass2`): seeded page sample per volume (`aa_evidence.SEED = 20261221`),
   `pdftoppm -r 200`, Tesseract 5.5.4 `best:mya` psm 6 with per-symbol boxes, alignment with CST by `align.py`, then every aa sign in the aligned text is
   recorded with its context (plain / stack / kinzi, medials, ေ), the CST spelling, the OCR's reading at that spot, whether the letter before the sign matched
   ("anchored") and the sign's box. 4,196 pages, 298,293 signs, 77 volumes. Full file `data/aa-evidence/examples.jsonl` (122 MB, regenerable, not kept here);
   a 2,000-line seeded sample is `evidence-data/examples-sample-2000.jsonl`.
3. **Glyph check** (`aa_pack.py`): logistic regression on the sign's pixels, trained only on settled controls (plain ခ ဂ ပ ဝ tall; plain က တ မ န ရ သ လ ယ short)
   per scan family; held-out accuracy 96.2% (KBRL) and 91.1% (DhammaDownload). Snapping boxes to the ink was tried and made it worse, so it is off.
4. **Dictionaries** (`just aa-dict`): the same context counts in the modern Myanmar-authored Pali dictionaries (`pali-myanmar-dictionaries` v0.3.0).
5. **Review pack** (`just aa-pack`): 175 static pages, one per context, sign boxed in red, with tall/short/unclear buttons. `just aa-pack-serve` serves it on
   loopback port 6031. The HTML copies in [pack/](pack/) point to the crops in `data/aa-evidence/crops/`, so they show images only on a machine that ran the collect step.
6. **Hypotheses** (`just aa-hypotheses`): claims from a third-party model (Gemini) tested against the print, never treated as evidence.
7. **Decisions** came from the Tech Lead after browsing the pack: record in REPORT.md. Final status: no context left open; everything follows the print
   except plain ဒ, က္ခ (decided before the evidence) and plain င (decided; not in the scans).

## What is in this folder

| File | What |
|---|---|
| `REPORT.md` | findings, evidence, caveats, recommendations, decisions (the main document) |
| `evidence-table.md` | per-context counts: found, VRI tall/short, OCR tall/short/other, glyph tall/short/unsure, status |
| `hypotheses.md` | Gemini's claims tested against the print |
| `pack/` | the review-pack HTML pages (index.html, hypotheses.html, one per context) |
| `evidence-data/` (not `data/`, which `.gitignore` excludes) | `summary.json`, `context-index.json`, `volmap.json`, `dict-contexts.json`, a 2,000-line sample of the examples |
| `scripts-as-run/` | the code exactly as run (aa_evidence.py, aa_pack.py, align.py with the added `lines` argument, dictionary and hypothesis scripts, the justfile recipes) |

## Reproduce

Needs the sibling checkouts named in `AGENTS.md`, `winmetta-platform-private` with its scan cache, `poppler`, `tesseract` 5.x, `zstd`, `uv`.
`just aa-probe && just aa-collect --pages 30 && just aa-collect --pages 35 --tag pass2 && just aa-dict && just aa-pack && just aa-hypotheses`.
About 30 minutes on 8 cores. Versions: tesseract 5.5.4, poppler 26.04.0, uv 0.13.10, Python 3.13.13, numpy 2.5.5; model `tessdata_best@e12c65a9`
(`models.lock.json`); inputs at the time: tipitaka-xml `25335020`, pali-myanmar-dictionaries `4d2684f`, winmetta-platform-private `bd90afe`.
Re-runs of the sample are identical for the same seed; Tesseract output may differ a little across versions.

## Limits (read before reusing the numbers)

- Human review was by sampling: the Tech Lead looked at a few examples of each group on every context page, confirmed the readings per group and found the groups that differ from CST. Individual items were not all confirmed (thousands), and no per-item decisions are saved (the pack's buttons were not used). A saved, labelled test set would need those clicks.
- "Print" counts are Tesseract's reading plus a glyph check trained on Tesseract-agreeing controls: they are not independent of each other.
- Alignment with CST keeps only lines at least 70% similar to the OCR, which favours what Tesseract reads well.
- The Tipiṭaka root texts only: nothing here covers Burmese prose or commentaries (plain င never occurs in the root texts).
- Scan PDFs, page images and crops come from private caches and KBRL labels online access non-commercial: **never commit `data/` or the crops**; the HTML here holds no scan content.

## Next analyses (ideas, not started)

- A human-checked sample from this pack saved as data (a labelled aa test set) to measure the glyph check honestly.
- Measure how often each Tesseract model gets tall/short wrong on the print and use it to guide fine-tuning (see `label.py` and the PyLaia work).
- Repeat for other correctness classes in Myanmar OCR: ဉ/ည, ဥ/ဦ, ှ vs ဟ, kinzi, ၎င်း, punctuation, digits, Zawgyi/Win Innwa conversion errors.
- Extend to Burmese prose books (Dhamma Library PDFs) where plain င, ဓ and medial forms occur.
