# winmetta-myanmar-ocr

Benchmark (and later fine-tuning) of Tesseract for Burmese text in **Unicode, Zawgyi and Win Innwa** fonts.

## What the benchmark does

1. **Models.** Downloads the six official Burmese models, pinned to commits and checksummed:
   `mya` and `script/Myanmar` from [tessdata](https://github.com/tesseract-ocr/tessdata),
   [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) and
   [tessdata_best](https://github.com/tesseract-ocr/tessdata_best) (Apache-2.0).
2. **Text.** Samples seeded ground truth: Burmese prose from Win Metta's posts and Pali in Myanmar script from the
   Tipitaka (VRI `tipitaka-xml`): 30 lines and 4 paragraphs of each.
3. **Images.** Draws every text in 12 fonts (4 Unicode, 4 Zawgyi, 4 Win Innwa) with Chrome, converting the text
   with Win Metta's own converter first. Each image is made clean and as a degraded scan (blur, skew, noise, JPEG).
4. **Run and score.** Runs every model on every image and reports the character error rate (CER) by model, font
   kind, genre and image kind, against both the Unicode truth and the legacy truth, and for Zawgyi also after
   converting the OCR output to Unicode.

## Run it

Needs Chrome, `tesseract` (5.x), Node, `uv`, and sibling checkouts of `winmetta-platform`,
`myanmar-burmese-legacy-fonts` and `tipitaka-xml` (see `paths.py` to point elsewhere).

```bash
just install
just bench
```

Results: `data/results/summary.md` and `scores.csv`. `just` lists every step; `just run --limit 20` is a smoke test.

### Real pages

Put PDFs in `data/real-src/<name>/book.pdf` (names are listed in `real.py`), then:

```bash
just import-real     # cut real pages and lines into data/real/
just real-status     # which scan pages still need a corrected text
just render run report
```

A Zawgyi PDF with a text layer gives real line crops with automatic truth. Scans only get a draft; correct
`NAME.draft.txt` against the page image and save it as `NAME.txt` so the page counts in the benchmark.

### KBRL pilot lines

`uv run python scripts/kbrl_pilot.py` cuts Pali lines from two KBRL PDFs in the private repo's cache (see
`AGENTS.md`). `just render run report` then scores them as `kbrl-scan-pali` and `computer-edition-pali`.

### Labeling lines

`just label-serve` runs a local page to type or correct the text of real line crops (see
[AGENTS.md](AGENTS.md)). A web service for invited volunteers is
[planned but on hold](docs/labeling-service.md).

## Caveats

Synthetic pages drawn from clean fonts are easier than real scans, so treat the scores as relative between
models, not as the accuracy you will get on a book. The fonts have mixed licences (see `AGENTS.md`); nothing
generated is committed.
