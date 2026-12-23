# AGENTS.md: winmetta-myanmar-ocr

Read the workspace `AGENTS.md` first (`../AGENTS.md`); this file only adds what is specific to this repo.

## What this is

A benchmark, and later a fine-tuning workspace, for Burmese OCR with Tesseract. Goal: an OCR that reads
Burmese in **Unicode, Zawgyi and Win Innwa fonts** (older Dhamma books), offline in the browser and online.
Today it benchmarks the six official Tesseract Burmese models (`mya` and `script/Myanmar` from
`tessdata`, `tessdata_fast`, `tessdata_best`) on synthetic pages. Fine-tuning comes next.

## Layout

- `src/winmetta_myanmar_ocr/`: `paths.py` (where sibling checkouts live), `fonts.py` (the 12 fonts),
  `models.py` (pinned downloads, checksums in `models.lock.json`), `corpus.py` (seeded text sample),
  `legacy.py` + `scripts/convert.mjs` (conversion with winmetta-platform's converter), `render.py`
  (Chrome drawing, scan degradation, manifest), `run.py` (tesseract), `report.py` (CER), `cli.py`.
- `data/`: everything generated, git-ignored. Rebuild with `just bench`.
- `real.py`, `data/real-src/<name>/book.pdf` (PDFs downloaded by hand from the Dhamma Library, git-ignored) and
  `data/real/`: real pages. A Zawgyi PDF with a text layer gives line crops with automatic truth (`NAME.json`).
  Scans get `NAME.png` + `NAME.draft.txt` (best-model OCR, NOT truth); a person corrects it and saves `NAME.txt`.
  `just align-cst` makes line crops with automatic truth for scanned Pali pages by aligning the draft with CST
  (`align.py`, font kind `real-scan-pali`).
  Only `NAME.txt` and `NAME.json` enter the benchmark (`just import-real`, `just real-status`, then `just render run report`).

## Analyses (`docs/analyses/`)

Finished analyses are kept in `docs/analyses/YYYY-MM-DD-topic/` (README, report, tables, small data, scripts as run, HTML), indexed in
`docs/analyses/README.md`. Add a folder for each new analysis (Myanmar-language correctness, OCR improvement). Keep scans, crops and other `data/` content out.
The first one is the tall/short aa study (`aa_evidence.py`, `aa_pack.py`, `scripts/aa_dict_contexts.py`, `scripts/aa_hypotheses.py`; `just aa-*` recipes).

## Labeling tool (`label.py`)

Gets human-verified text for real line crops, to train and fairly test a recognizer.
`just label-prepare` finds lines on the 9 scan pages (PP-OCR detector, `scripts/page_detect.py` run in
`data/pylaia-env`), drafts each with Tesseract `best:mya` (rereading blank lines with `--psm 13`, as the benchmark does) and PyLaia, and orders the queue by engine disagreement.
The text box is prefilled with Tesseract's draft after `clean_draft` replaces its usual lookalikes for ၊ ။ ံ. It is still a draft:
the page shows the raw one beside it, and the queue keeps the raw text.
`just label-serve` runs a loopback-only page on **port 6030** (this repo's range is 6030–6039, listed in the
workspace `AGENTS.md` port table) and `just label-stop` stops it. Labels append to
`data/label/labels.jsonl` with `label_source` (`human-verified`, `human-corrected` or `discarded`); `just label-export`
writes PyLaia files to `data/label/export/`.

- The train/test split is by page and frozen in `data/label/splits.json`. Never train on `test`, and never
  move a page between splits after labeling starts.
- Drafts are never labels. No text from Google services (Cloud Vision, Gemini) goes into labels: their terms
  restrict training on the output. Benchmarking against them is fine.
- Characters outside the PyLaia `syms.txt` are skipped on export and reported; a new symbol means a new output
  size, so it cannot fine-tune the current checkpoint.

Labeling is local for now. A web service for invited volunteers is on hold: see
[docs/labeling-service.md](docs/labeling-service.md) and do not start building it unless asked.

## KBRL scan pilot (`scripts/kbrl_pilot.py`)

The private repo `winmetta-platform-private` keeps Tipitaka Pali PDFs (KBRL Sixth Synod scans and computer edition,
DhammaDownload 2010 scans, see its `docs/dhamma-resources.md`) in `download/.cache/dhamma-books/`. They are image-only.
The pilot reads the Pārājika volume from two KBRL sets read-only: the scan (`000001.pdf`, source `kbrl-scan`) and the
computer edition (`004258.pdf`, source `kbrl-computer-edition`). It aligns 20 seeded pages of each with `vin01m.mul.xml`
using `align.py`, records the source in each line's `.json`, reports yield per source, and writes only to
`data/kbrl-pilot/`. `just render run report` then scores those lines (`pilot.py`, font kinds `kbrl-scan-pali` and
`computer-edition-pali`). The computer edition is clean typeset pages: use it as extra data, and keep its scores separate
from real print. Never copy those PDFs, their page images or line crops into a repo, and do not publish a model or
data from them until the rights are checked (KBRL labels online access non-commercial).

## Inputs from other checkouts (override with env vars, see `paths.py`)

`winmetta-platform` (converter and Burmese posts), `myanmar-burmese-legacy-fonts` (all fonts),
`tipitaka-xml/mymr` (Pali in Myanmar script). Read-only: never write into them.

**Pali ground truth is the corrected copy.** `paths.CST_MYMR` is `data/vri-mymr-aa-fixed/` when it exists (VRI's text with the
tall ါ / short ာ corrections applied, git-ignored, never to be published: VRI's licence does not allow redistribution),
else the raw `tipitaka-xml/mymr`. Build it with `just vri-fixed` (the `tools/vri-aa-fix/` tool, decided, settled and accepted rules only) and rebuild it when the rules change. Analysis of
VRI versus print (`aa_evidence.py`) must use `CST_MYMR_RAW`, never the corrected copy. Env vars: `TIPITAKA_XML_MYMR` (raw),
`TIPITAKA_XML_MYMR_FIXED` (corrected).

## Rules

- **Unicode is the product.** OCR output for Win Metta is always Unicode. Zawgyi and Win Innwa only appear
  as input fonts. Never write new Win Metta text in a legacy encoding.
- **Truth is honest.** Legacy truth text comes only from `@winmetta/myanmar-convert`; an item the encoding
  cannot express exactly is skipped for that font, never approximated.
- **Fonts and licences.** Several legacy fonts say "personal use" or have no licence. They are used here to
  draw test images on a developer's machine. Do not commit fonts, generated images or models, and do not
  publish a model trained on them until the licences are checked (see `myanmar-burmese-legacy-fonts/README.md`).
- **Reproducible.** Sampling is seeded (`corpus.SEED`), models are pinned to commits. Say so in results.
- **Drafts are not truth.** Never copy a `.draft.txt` to `.txt` without a person checking it against the page image,
  or the benchmark scores the model against itself.
- **Synthetic is not real.** Scores on drawn pages are an upper bound. Add real scans to `data/real/` before
  deciding anything about accuracy.
- Work through the `github-pr-workflow` skill. Python is checked by running `just bench` on a small subset;
  the only unit tests are those of `tools/vri-aa-fix` (`just test-vri-aa-fix`; run them when you change `rules.py`).
- **Hooks and CI.** `lefthook.yml` runs ruff (real errors only), actionlint and gitleaks on commit and a Conventional Commits
  check on the message (`just install` installs them). CI job `checks` (`.github/workflows/ci.yml`) runs the same on every file plus
  a compile check, the `vri-aa-fix` tests, a full-history secret scan and a Conventional Commits check of the PR title and commits; `just check` runs it locally.
  The default branch ruleset requires `checks`. Never bypass hooks unless the user asks.
- **Dependency updates.** `.github/dependabot.yml` opens monthly PRs (05:00 Pacific): one grouped PR for minor and patch Python
  updates (`uv`, prefix `chore(deps)`), one for GitHub Actions (prefix `ci`); majors come as separate PRs. Dependabot does not read
  `mise.toml` or `.python-version`, so the Python, uv and just pins are checked by hand (verify the latest version at its source).
