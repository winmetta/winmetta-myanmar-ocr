# Task runner for winmetta-myanmar-ocr (https://just.systems; installed by the org bootstrap).
# Run `just` with no arguments to list every recipe. Recipes run from the repo root and wrap
# `uv run winmetta-myanmar-ocr <command>`; see README.md and AGENTS.md.
#
# Deliberately NOT here: anything that changes live systems. This repo only reads other
# checkouts and writes under data/.

set quiet

# Show this help (the default when you type `just`).
[private]
default:
    echo "winmetta-myanmar-ocr: Burmese OCR benchmark and fine-tuning"
    echo
    echo "Usage: just <recipe> [args]      Example: just run --models best:mya"
    echo "       just --show <recipe>      Show what a recipe runs"
    echo
    just --list --unsorted --list-heading '' --list-prefix '  '

# Install locked Python dependencies (uv sync) and the git hooks (lefthook install, when lefthook is available).
[group('setup')]
install:
    uv sync --locked
    command -v lefthook >/dev/null && lefthook install || echo "lefthook not found: run 'mise use -g lefthook' to get the git hooks"

# Build data/vri-mymr-aa-fixed/ from the sibling tipitaka-xml/mymr: VRI's Pali text with the tall ါ / short ာ corrections (decided, settled and accepted rules). Never written into tipitaka-xml, never to be published. Option: a different source folder.
[group('setup')]
vri-fixed src="../tipitaka-xml/mymr":
    #!/usr/bin/env bash
    set -euo pipefail
    src=$(realpath "{{src}}")
    out="$PWD/data/vri-mymr-aa-fixed"
    cd tools/vri-aa-fix
    python3 -m vri_aa_fix apply "$src" "$out"

# Run the unit tests of tools/vri-aa-fix (standard library only).
[group('setup')]
test-vri-aa-fix:
    cd tools/vri-aa-fix && python3 -m unittest discover -s tests -t .

# Download the six official Tesseract Burmese models into data/models/, pinned to commits and checksummed. Needs network.
[group('benchmark')]
fetch:
    uv run winmetta-myanmar-ocr fetch

# Sample the ground-truth text (Burmese prose from winmetta-platform, Pali in Myanmar script from tipitaka-xml). Options: --lines N --paragraphs N.
[group('benchmark')]
corpus *args:
    uv run winmetta-myanmar-ocr corpus {{ args }}

# Draw the corpus in all 12 fonts (Unicode, Zawgyi, Win Innwa) with Chrome and write the manifest. Needs Chrome, node and the sibling checkouts. Option: --fonts ID...
[group('benchmark')]
render *args:
    uv run winmetta-myanmar-ocr render {{ args }}

# Cut real pages from the PDFs in data/real-src/ into data/real/: line crops with automatic truth (Zawgyi text layer) and scan pages with a draft text to correct by hand. Needs poppler (pdftoppm, pdftotext).
[group('benchmark')]
import-real:
    uv run winmetta-myanmar-ocr import-real

# For scanned Pali pages (pali-parajika), make line crops with automatic truth by aligning the draft OCR with the CST text in tipitaka-xml. Rough truth: see align.py for its limits.
[group('benchmark')]
align-cst:
    uv run winmetta-myanmar-ocr align-cst

# List scan pages whose draft still needs a human-corrected NAME.txt before they count in the benchmark.
[group('benchmark')]
real-status:
    uv run winmetta-myanmar-ocr real-status

# Run every model on every image with the tesseract CLI. Resumable. Options: --workers N, --limit N (smoke test), --models best:mya ...
[group('benchmark')]
run *args:
    uv run winmetta-myanmar-ocr run {{ args }}

# Score the results and write data/results/summary.md and scores.csv.
[group('benchmark')]
report:
    uv run winmetta-myanmar-ocr report

# The whole benchmark from scratch: fetch, corpus, render, run, report.
[group('benchmark')]
bench: fetch corpus render run report

# List the fonts used and whether each file is found.
[group('benchmark')]
fonts:
    uv run winmetta-myanmar-ocr fonts

# Find lines on the real scan pages (PP-OCR detector) and draft each with Tesseract and PyLaia, ordered by engine disagreement. Needs data/pylaia-env, a trained PyLaia checkpoint and the detector in data/models/ppocr-det/.
[group('labeling')]
label-prepare:
    uv run winmetta-myanmar-ocr label-prepare

# Run the local labeling page at http://127.0.0.1:6030 (loopback only; labels go to data/label/labels.jsonl). Runs until Ctrl-C or `just label-stop`.
[group('labeling')]
label-serve:
    uv run winmetta-myanmar-ocr label-serve

# Stop the labeling server this repo started (by pidfile; touches no other process).
[group('labeling')]
label-stop:
    uv run winmetta-myanmar-ocr label-stop

# Write the human-verified lines in PyLaia format under data/label/export/ (train and test, by page).
[group('labeling')]
label-export:
    uv run winmetta-myanmar-ocr label-export

# Scan staged changes for secrets (the org requires this in every repo).
[group('quality')]
secrets:
    gitleaks git --staged --redact

# Tall ါ vs short ာ evidence from the printed Pali Tipitaka scans (private repo cache, read only). Writes only under data/aa-evidence/.
# Which CST files does each scan volume hold? Needs poppler, tesseract, the best model and the sibling tipitaka-xml and winmetta-platform-private checkouts.
[group('aa-evidence')]
aa-probe:
    uv run python -m winmetta_myanmar_ocr.aa_evidence probe

# Sample pages of every volume, align with CST and record each aa sign (seeded). Option: --pages N (per volume), --tag NAME (a second sample), --only kbrl/000001 ...
[group('aa-evidence')]
aa-collect *args:
    uv run python -m winmetta_myanmar_ocr.aa_evidence collect {{args}}

# Count tall/short by context in the modern Myanmar-authored Pali dictionaries (needs zstd and the pali-myanmar-dictionaries checkout).
[group('aa-evidence')]
aa-dict:
    uv run python scripts/aa_dict_contexts.py

# Glyph check, evidence table (data/aa-evidence/evidence-table.md) and the review pack (data/aa-evidence/pack/).
[group('aa-evidence')]
aa-pack:
    uv run python -m winmetta_myanmar_ocr.aa_pack build

# Serve the review pack at http://127.0.0.1:6031/pack/ (loopback only). Runs until Ctrl-C or `just aa-pack-stop`.
[group('aa-evidence')]
aa-pack-serve:
    #!/usr/bin/env bash
    set -euo pipefail
    cd data/aa-evidence
    python3 -m http.server 6031 --bind 127.0.0.1 &
    echo $! > serve.pid
    trap 'kill $! 2>/dev/null; rm -f serve.pid' EXIT
    wait

# Stop the review-pack server this repo started (by pidfile; touches no other process).
[group('aa-evidence')]
aa-pack-stop:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f data/aa-evidence/serve.pid ]; then kill "$(cat data/aa-evidence/serve.pid)" 2>/dev/null || true; rm -f data/aa-evidence/serve.pid; echo stopped; else echo "no pidfile"; fi

# Test the third-party (Gemini) claims against the print: writes data/aa-evidence/hypotheses.md and pack/hypotheses.html. Run after `just aa-pack` and `just aa-dict`.
[group('aa-evidence')]
aa-hypotheses:
    uv run python scripts/aa_hypotheses.py

# Lint: real Python errors (ruff, see pyproject.toml), GitHub Actions workflows (actionlint) and a secret scan of staged changes (gitleaks).
[group('quality')]
lint:
    uvx ruff@0.17.8 check src scripts
    actionlint
    gitleaks git --staged --redact --no-banner

# Everything CI runs, in CI's order: locked install, hooks on every file, compile, vri-aa-fix tests, secret scan of the whole history.
[group('quality')]
check:
    uv sync --locked
    lefthook run pre-commit --all-files
    uv run python -m compileall -q src scripts
    just test-vri-aa-fix
    gitleaks git --redact --no-banner
