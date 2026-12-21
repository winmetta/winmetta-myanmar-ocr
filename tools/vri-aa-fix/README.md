# vri-aa-fix

Corrects tall ါ (U+102B) versus short ာ (U+102C) in the VRI Myanmar-script Tipitaka XML
(`tipitaka-xml/mymr`, UTF-16), so the OCR work aligns scans against text that follows the printed books.
Python standard library only; run from this folder (`tools/vri-aa-fix/`), or use `just vri-fixed` from the repo root.

```bash
python3 -m vri_aa_fix report  ../../../tipitaka-xml/mymr [--include-provisional] [--include-inferred]  # counts per context, examples
python3 -m vri_aa_fix changes ../../../tipitaka-xml/mymr --out changes.tsv   # file, offset, line, context, old, new
python3 -m vri_aa_fix apply   ../../../tipitaka-xml/mymr ../../data/vri-mymr-aa-fixed   # local corrected copy
python3 -m vri_aa_fix check   ../../data/vri-mymr-aa-fixed   # exit 1 if the rules would still change anything
python3 -m unittest discover -s tests -t .
```

- Rules are in `vri_aa_fix/rules.py`, each with a status: decided (Tech Lead), settled, accepted ("follows print"),
  provisional (off) and inferred (top-letter rule, off). A context with no rule is never changed. Evidence:
  `docs/analyses/2026-12-21-aa-tall-short/` and `docs/analyses/2026-12-21-nga-burmese-prose/`.
- Only U+102B/U+102C code units are replaced (same length; BOM, CRLF and every other byte kept). The source folder is
  never written, and `apply` refuses an output folder inside it. It is idempotent.
- **Never publish the output.** VRI allows non-commercial use with attribution but gives no right to redistribute
  modified text. The corrected copy stays under `data/` (git-ignored). Upstream, the fix belongs in VRI's generator
  (`tipitaka-xml/conversion scripts/Deva2Mymr.cs`, lines 235-253); that needs the Tech Lead's yes first.
