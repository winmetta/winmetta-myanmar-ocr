# Analysis 2026-12-21: plain င + aa sign in Burmese prose (tall ငါ or short ငာ)

Done 2026-12-21 for the Tech Lead. The earlier Pali analysis ([2026-12-21-aa-tall-short](../2026-12-21-aa-tall-short/README.md)) could not test plain င
before an aa sign, because no Tipiṭaka root text has one. The Tech Lead decided ငါ is tall; mlr, the VRI correction tool and the Pali converter keep it
provisional. This analysis looks for print evidence in Burmese prose. It reports evidence only. Findings: [REPORT.md](REPORT.md).

## Steps

1. **OCR every page** of the two local scanned Burmese books (`scripts-as-run/nga_collect.py`): `nissaya-parajika` (396 pages, a Pali nissaya with Burmese
   translation) and `prose-kachin-towns` (38 pages, Burmese prose). Tesseract 5.5.4 `best:mya`, psm 6, 200 dpi, `OMP_THREAD_LIMIT=1`, 8 processes.
   20 pages took 9 s; all 414 pages took about 2.8 minutes. Every aa sign is recorded with its head letter, medials, ေ, the OCR call (tall or short), box and a
   small crop (crops stay in `data/nga-prose/`, git-ignored).
2. **Glyph check** (`scripts-as-run/nga_pack.py`), as in the earlier study but trained **per book** on that book's own settled control syllables
   (tall: plain ခ ဂ ပ ဝ; short: plain က တ မ န ရ သ လ ယ, where the OCR call agrees). Held-out accuracy by page: nissaya 93.2%, Kachin 90.5%.
3. **Review pack** (`data/nga-prose/pack/`, `index.html`): the crop with the sign boxed, the OCR call, the glyph call and four buttons. Serve it with
   `cd data/nga-prose && python3 -m http.server 6032 --bind 127.0.0.1` (port 6032, from this repo's range; stop that process when done), then open <http://127.0.0.1:6032/pack/>.
4. **Poetry book text layer** (`scripts-as-run/nga_poetry.py`): the Zawgyi text layer converted with `@winmetta/myanmar-convert` (via `scripts/convert.mjs`), the
   code point after plain င (text layer) kept apart from the printed shape (word crops, plus a Tesseract reading of each word image).
5. **Four more books** (added after the Tech Lead approved the download in `download-request.md`): OCR the same way with `nga_collect.py` (it looks in `data/nga-prose-src/` too), their text layers with `scripts-as-run/nga_textlayer.py`, English lines marked with `nga_english.py`.
6. **Other sources** read as data (not evidence of print): see REPORT.md section 5. Also scripts-as-run/nga_textlayer.py and nga_english.py.

## Files

| File | What |
|---|---|
| `REPORT.md` | findings, table, exceptions, limits, whether more books are needed |
| `evidence-data/counts-nga.md` | plain-င counts by context and book (OCR and glyph readings) |
| `evidence-data/deviations.md` | every plain head where the OCR reading differs from the modern rule (short contexts of 10 or so characters of OCR text, no images) |
| `evidence-data/summary.json` | glyph-check accuracy and group counts |
| `evidence-data/poetry-text-layer.jsonl` | the 249 text-layer examples (page, short Unicode context, text-layer call, Tesseract call) |
| `scripts-as-run/` | the five scripts exactly as run (they live in `scripts/` of the repo) |
| `download-request.md` | the four extra books (downloaded after the Tech Lead said yes) |
| `evidence-data/textlayer.json` | text-layer counts and short Unicode contexts for the four extra books |

## Reproduce

Needs `data/real-src/{nissaya-parajika,prose-kachin-towns,poetry-ngwe-taye}/book.pdf` (hand-downloaded, git-ignored), the four extra PDFs in `data/nga-prose-src/<name>/book.pdf` (URLs in [download-request.md](download-request.md)), `poppler`, `tesseract` 5.x, `uv`, node and the winmetta-platform checkout. `nga_pack.py` needs every book collected first.
```
uv run python scripts/nga_collect.py --book nissaya-parajika --pages 1-396
uv run python scripts/nga_collect.py --book prose-kachin-towns --pages 1-38
uv run python scripts/nga_collect.py --book constitution-2008 --pages 1-424
uv run python scripts/nga_collect.py --book mhyaw-lin-chet --pages 1-79
uv run python scripts/nga_collect.py --book shwe-gyin-nikaya --pages 1-141
uv run python scripts/nga_collect.py --book sape-wutsan-3 --pages 1-43
uv run python scripts/nga_textlayer.py && uv run python scripts/nga_english.py
uv run python scripts/nga_pack.py && uv run python scripts/nga_poetry.py && uv run python scripts/nga_pack.py   # last run links the poetry page
```
Inputs at the time: models `tessdata_best@e12c65a9` (`models.lock.json`), the three PDFs as downloaded 2026-12-20 and the four as downloaded 2026-12-21.

## Limits

Nothing here is confirmed by a person (0 items). The OCR calls and the glyph check come from the same OCR and are not independent. Tesseract is weak on the
old nissaya print (many misread letters), so a "found" example is a candidate until someone looks. Crops, page images and PDFs are never committed.
