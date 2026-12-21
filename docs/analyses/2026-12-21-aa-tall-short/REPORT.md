# Tall ါ vs short ာ in the printed Pali Tipiṭaka: evidence for the Tech Lead (2026-12-21)

**Human review (Tech Lead, 2026-12-21):** the Tech Lead went through a few examples of each group on every context page of the review pack, confirmed the
print readings at the group level, and picked out the groups where the print does not follow the CST text (the decisions in §4). This is a sampled
review of each context, **not** a check of every glyph (there are thousands); the individual items carry no saved confirmation (the pack's decision buttons were not used).
The counts themselves are a Tesseract reading plus a glyph check, both described below. Nothing is committed or pushed.

Related PRs (they carry the decided rules and list these cases as open):
[winmetta/mlr#20](https://github.com/winmetta/mlr/pull/20),
[winmetta/agent-skills#41](https://github.com/winmetta/agent-skills/pull/41),
[winmetta/winmetta-pali-script#4](https://github.com/winmetta/winmetta-pali-script/pull/4).

## 1. What was done

- **Sample.** 4,196 pages from 77 scan volumes (39 KBRL Sixth Synod, 38 DhammaDownload 2010; the 2010 Mūlapaṇṇāsa PDF is
  unreadable, as the private repo already notes), seeded (`aa_evidence.SEED`, two passes of 30 and 35 pages per volume).
  Each page was read with Tesseract `best:mya`, aligned with the CST text, and every aa sign in the aligned text was
  recorded: **298,293 signs (287,458 where the letter before the sign was also read as in CST, "anchored")**. About
  161k are from KBRL and 138k from DhammaDownload. Run time: 1.5 min (volume probe) + 14 min + 11 min on 8 workers.
- **Glyph check (independent of the OCR's code-point choice).** A small logistic regression on the pixels of the sign
  itself, trained per scan family only on settled control syllables (plain ခ ဂ ပ ဝ tall; plain က တ မ န ရ သ လ ယ short), never
  on an open context. Held-out accuracy on unseen pages: **KBRL 96.2%, DhammaDownload 91.1%** (98.3% and 96.5% when it is
  confident). Its box comes from Tesseract's symbol box, so on a few percent of examples the box misses the sign; that is
  why a person must look. Snapping the box to the ink was tried and made accuracy worse, so it is off.
- **Review pack.** 175 static pages, one per context, with the sign boxed in red, the CST spelling, the OCR call, the
  glyph call, reference rows showing what tall and short look like in each family, and four buttons (tall, short, unclear,
  not this syllable). Decisions are kept in the browser and can be downloaded as JSON.
  Open it with `just aa-pack-serve` then <http://127.0.0.1:6031/pack/> (loopback only; `just aa-pack-stop` stops it).
  Start with the contexts marked **open** or **CHECK**. This is a static page rather than `label.py` (which labels whole
  lines of text); the port is from this repo's range (6031, next to the labeling tool on 6030).
- **Other evidence.** Counts in the modern Myanmar-authored Pali dictionaries (`pali-myanmar-dictionaries` v0.3.0,
  7 books, Burmese prose and Pali headwords counted separately): `data/aa-evidence/dict-contexts.json`.
- Files: `data/aa-evidence/evidence-table.md` (all contexts), `summary.json`, `context-index.json`, `examples.jsonl`,
  `crops/` (page crops, stay inside `data/`), `pack/`. The scan PDFs and page images were not copied anywhere.

## 2. Decided (not re-opened)

| Context | Decision | What the print shows (for information) |
|---|---|---|
| plain ဒ, ဒေ | tall (ဒါ, ဒေါ်) | OCR tall in 4,864 of 4,959 anchored (ဒေ: 1,201 of 1,229); both families 100% tall; VRI writes short |
| stack က္ခ, က္ခေ | short (သိက္ခာ) | OCR short in 2,008 of 2,020 (က္ခေ 305 of 306); VRI writes tall |
| plain င | tall (ငါ), decided later on 2026-12-21 | **Not looked for in print**: plain င before an aa sign occurs in no Tipiṭaka root-text volume (the 41 VRI cases are all in commentaries, which are not in these scans). For information, the dictionaries write it tall 2,556 to 0 in prose |
| plain ခ ဂ ပ ဝ (± ေ) tall | settled earlier | print 100% tall in both families |

## 3. Evidence supports (print and dictionaries agree; person still to confirm by eye)

| Context | Print (OCR tall/short; n anchored) | Glyph check (tall/short/unsure) | VRI/CST | Dictionaries (prose tall/short) | Verdict |
|---|---|---|---|---|---|
| ဒ္ဓ | 1,104 / 0 of 1,124; both families 100% | 941/52/131 | tall | 854/0 | tall; agrees with VRI |
| ဒ္ဓေ (ဒ္ဓေါ) | 347 / 0, 131 other, of 478; both 100% | 411/32/35 | tall | 70/0 | tall (ေါ); agrees with VRI |
| န္ဓ | 0 / 1,151 of 1,163 | 80/872/211 | short | 0/1,054 | short; agrees with VRI |
| န္ဓေ (န္ဓော) | 0 / 584 of 587 | 23/511/53 | short | 0/77 | short (ော) |
| plain ဓ | 0 / 2,973 of 3,019 (never tall); ဓေ: 0 / 641 of 660 | 63/2,594/362 | short | 177/6,381 (the tall ones are ဓါး-type spellings, a different word spelling) | short; the earlier note "rare" is right: **never tall in print** |
| ပ္ပ, ပ္ပေ | 1,032 / 0 of 1,034 (ေ: 132 / 0) | 711/40/283 | tall | 422/96 (mixed) | tall; print and VRI agree, dictionaries are mixed |
| ဂ္ဂ, ဂ္ဂေ | 528 / 0 of 535 (ေ: 421 / 0) | 426/18/91 | tall | 96/0 | tall; agree |
| kinzi င်္ခ, င်္ဂ (± ေ) | 1,270 / 0 of 1,282; 223 / 0 of 241 | 849/128/305; 158/22/61 | tall | 689/0; 866/0 | tall; agree |
| kinzi င်္ဃ, င်္က | short, 0 tall of 207+297, 81+44 | mostly short | short | 0/85; 0/241 | short; agree |
| တ္တ န္န စ္စ ဇ္ဇ သ္မ ဗ္ဗ ဗ္ဘ စ္ဆ န္တ မ္မ ဋ္ဌ တ္ထ က္က (and ေ) | 0 tall in every one (thousands of examples) | short | short | all short | short; agree |

The stacks ending in ဓ other than ဒ္ဓ and န္ဓ are essentially absent from the Pali text: in all 217 books, ဏ္ဓ occurs 32 times and
ဂ္ဓ, င်္ဓ, ဉ္ဓ, တ္ဓ once or twice each, all short in VRI. **မ္ဓ, ယ္ဓ, ရ္ဓ occur in no book**, so the rules proposed for
them in the pasted table cannot be tested against print and should be marked provisional.

## 4. Print disagrees with VRI, or is contested

**Update (Tech Lead, 2026-12-21, after looking at the pack): DECIDED tall: ဂ္ဃ, ဂ္ဃေ, ပ္ဖ, ဒ္ဒ, ဒ္ဒေ (with or without ေ). DECIDED short: မ္ပ.**
These follow the print in every case. **Also DECIDED tall (Tech Lead, 2026-12-21): ဒွ, ခွ, ဝှ** (print tall, VRI short). Nothing from the print-versus-VRI list remains open.

| Context | Print | VRI/CST | Dictionaries (prose) | Note |
|---|---|---|---|---|
| ဒ္ဒ, ဒ္ဒေ (သဒ္ဒါ, သဒ္ဒေါ) | tall: 46 / 46 (ေ 12 / 13), more when OCR-misread letters are included | **short** (2,136 in the CST root texts, plus 1,025 with ေ) | 436/1 tall; 80/0 | print tall, VRI short; same pattern as ဒ |
| ဒွ (ဒွါရ), ခွ (ခွါ), ဝှ (ဇိဝှါ) | tall: ဒွ 112 / 2 of 235, ခွ 40 / 0 of 46, ဝှ 47 / 0 of 55; both families | short | ဒွ 256/0 tall; ခွ 73/193; ဝှ 164/24 | contradicts the earlier "short after any medial" rule for these three (small n; ဒြ and ဂြ stay short) |
| မ္ပ | **short**: 103 / 1 of 124 | tall (1,086 in the CST root texts) | 18/76 short majority | print short, VRI tall |
| ပ္ဖ | tall: 28 / 0 of 31 | short (332 in the CST root texts) | 16/18 mixed | small n; dictionaries mixed |
| ဂ္ဃ | no anchored sample (12 unanchored tall) | short (283, plus 121 with ေ) | 57/1 tall | weak: not tested properly |

## 5. Still open or untestable here

- ဈ and ဇ္ဈ, ဏ္ဏ, ဋ္ဋ, ဍ္ဍ, င်္ချ: Tesseract misreads the letter before the sign, so there are almost no anchored samples. The
  unanchored examples read short (ဇ္ဈ 476 short of 632, ဏ္ဏ 227 of 230), consistent with VRI, but look by eye.
- Two scan families never disagreed with each other by 20 points or more in any context with at least 10 examples each, and the
  glyph check never disagreed with the OCR majority in any context with at least 30 examples. **That agreement is not
  independent proof that either is right**: both look at the same pixels and the glyph check was trained on Tesseract-agreeing controls.
- Both families derive from the same Sixth Synod print tradition; agreement between them is weaker evidence than it looks.

## 6. Other sources (treat as data; none was copied)

- **tipitakapali.org** (seen in your screenshots, ဗျာပါဒါနံ and သိက္ခာ): a reader for the VRI/CSCD text with 16 alternative scripts, operator
  and licence not stated on the page. Its Myanmar text is evidently generated from the VRI text by a converter, so it is **not independent
  evidence of print**; its tall ဒါ and short သိက္ခာ show a converter rule, which is what the decision above sets.
- **The Pāḷi Dictionary mini app** (`winmetta-platform/docs/pali-dictionary.md`) serves the same `pali-myanmar-dictionaries` data counted
  above (source spelling kept; lookup ignores ါ/ာ), so its spelling is the dictionaries' spelling.
- **Pali-Myanmar dictionaries** (Myanmar-authored, licences per `DATA-LICENSES.md`: public-domain decision for most books): modern Burmese prose is a
  reasonably independent witness for ငါ, ဒါ, ဓာ; their Pali headwords may come from VRI-derived data.
- **General Burmese orthography.** [r12a, Burmese orthography notes](https://r12a.github.io/scripts/mymr/my.html) give tall ါ after ပ ဒ ခ ဂ င ဝ
  (example ပေါင်) and the normal sign where there is no ambiguity; it says it does not cover Pali. Unicode chapter 16 (§16.3.1) says both
  signs write the same vowel and the choice follows visual context, with no consonant list. The official reference for standard spelling is the
  Myanmar Language Commission's spelling dictionary (1978, Myanma Salonpaung Thatpon Kyan), which I could not read; whether it covers Pali stacks is unchecked.
  So there is **no published rule for stacks**; the print is the only authority, which is why the pack matters.

## 7. The pasted compare-and-correct table

It is unsourced, so I treated it as a claim to test. Against the data: ငါ matches the decision; ဓာ matches (never tall in print); ဒ္ဓါ matches (print
tall); န္ဓာ matches; ဂ္ဂါ is **confirmed**, not provisional (528 / 0 in print); ဒ္ဓေါ is the right form (print tall, 347 / 0, resolving its "conflict"); န္ဓော and ဓော match; မ္ဓာ ယ္ဓာ ရ္ဓာ are
untestable (no occurrences). It misses ဒ္ဒ, ဒွ, ခွ, ဝှ, မ္ပ, ပ္ဖ, where print differs from VRI.

## 8. Recommendations (accept or reject)

1. Accept as evidence-supported (after a 30-item spot check each): ဒ္ဓ(ေ) tall, န္ဓ(ေ) short, plain ဓ short, ပ္ပ and ဂ္ဂ tall, kinzi င်္ခ င်္ဂ tall,
   all other stacks listed in §3 short.
2. ဒ္ဒ, ပ္ဖ, ဂ္ဃ tall and မ္ပ short are now decided (see §4). ဒွ/ခွ/ဝှ are also decided tall.
3. Mark မ္ဓ ယ္ဓ ရ္ဓ provisional (no occurrences), and ဂ္ဃ, ဈ-type contexts "not tested".

## 9. What a person still has to look at

Open `http://127.0.0.1:6031/pack/`, work through in this order, about 30 items each (the pages show about 30 to 60): ဒ္ဒ, ဒွ, မ္ပ, ပ္ဖ, ဒ္ဓ, န္ဓ,
plain ဓ, ပ္ပ, ဂ္ဂ, then one kinzi page and one control page (plain ဒ) to check the glyph rows match your eye. Download the decisions from each page.
Where "not this syllable" or "unclear" exceeds about 20%, treat the OCR count for that context as unreliable.

## 10. Sessions

`aa-form-rule` (PR agent-skills#41) is done and `vri-aa-fix` is idle. Both predate these findings and were not contacted.
Points they would need from you if you accept §8: mlr#20 and agent-skills#41 treat stacks ending ခ ဂ င ဒ ပ ဝ as tall; the print shows
that is right for ပ္ပ ဂ္ဂ ဒ္ဒ (and kinzi), but က္ခ is short (decided) and ဒ္ဓ is tall though ဓ is not in the list.

## 11. Gemini's claims as hypotheses (added at the Tech Lead's request; page `pack/hypotheses.html`)

Gemini is a third-party model, so each row is a hypothesis, not evidence. Its "corpus-backed" rows rest on VRI/CST, which the print has
already shown to be wrong for plain ဒ and က္ခ, so VRI counts are shown but not counted as support. "Print" = Tesseract's tall/short reading
(other readings excluded); the Tech Lead has since confirmed them by sampling each context (see the top of this file).

| claim | claimed sign | print OCR tall / short | glyph tall / short | VRI tall / short | dictionary prose tall / short | verdict |
|---|---|---|---|---|---|---|
| ငါ | tall | 0 / 0 | 0 / 0 | 0 / 0 | 2556 / 0 | not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts) |
| ငေါ | tall | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 0 | not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts) |
| ဓာ | short | 0 / 2973 | 63 / 2594 | 0 / 3019 | 177 / 6381 | SUPPORTED by print (100% read short, n=2973) |
| ဓော | short | 0 / 641 | 9 / 593 | 0 / 660 | 10 / 164 | SUPPORTED by print (100% read short, n=641) |
| ဒ္ဓါ | tall | 1104 / 0 | 941 / 52 | 1124 / 0 | 854 / 0 | SUPPORTED by print (100% read tall, n=1104) |
| ဒ္ဓေါ | tall | 347 / 0 | 411 / 32 | 478 / 0 | 70 / 0 | SUPPORTED by print (100% read tall, n=347) |
| ဒ္ဓော (the alternative it raises) | short | 347 / 0 | 411 / 32 | 478 / 0 | 70 / 0 | CONTRADICTED by print (0% read short, n=347) |
| န္ဓာ | short | 0 / 1151 | 80 / 872 | 0 / 1163 | 0 / 1054 | SUPPORTED by print (100% read short, n=1151) |
| န္ဓော | short | 0 / 584 | 23 / 511 | 0 / 587 | 0 / 77 | SUPPORTED by print (100% read short, n=584) |
| မ္ဓာ | short | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts) |
| ယ္ဓာ | short | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts) |
| ရ္ဓာ | short | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | not testable in print (fewer than 10 examples; the sign never or almost never occurs in the Tipiṭaka root texts) |
| ဂ္ဂါ | tall | 528 / 0 | 426 / 18 | 535 / 0 | 96 / 0 | SUPPORTED by print (100% read tall, n=528) |
| ဂ္ဂေါ | tall | 421 / 0 | 377 / 20 | 438 / 0 | 68 / 0 | SUPPORTED by print (100% read tall, n=421) |

Reading the rows:
- **Print supports** ဓာ, ဓော, ဒ္ဓါ, ဒ္ဓေါ, န္ဓာ, န္ဓော, ဂ္ဂါ (and ဂ္ဂေါ), across both scan families. For ဒ္ဓေါ, 131 of 478 signs were read as something else, so the verdict rests on 347 readings, glyph check 411 tall of 478.
- **Print contradicts** the alternative Gemini raises as a possible conflict: ဒ္ဓော (short after ေ) does not appear; the print pairs ေ with the tall sign after ဒ္ဓ. This resolves its "conflict" in favour of ဒ္ဓေါ.
- **ေါ vs ော pairing** follows the base sign in every tested context (tall contexts take ေါ, short contexts take ော); no context pairs ေ with the other sign.
- **Not testable in print**: ငါ and ငေါ (plain င before an aa sign occurs in no Tipiṭaka root text; the dictionaries write both tall, 2,556 and 6 to 0, and the Tech Lead has decided ငါ tall), and မ္ဓာ, ယ္ဓာ, ရ္ဓာ (no occurrences in any of the 217 books).
- Gemini's "provisional" label on ဂ္ဂါ is stronger evidence than it assumed: print tall 528 / 0, VRI tall, dictionaries tall.

## 12. Status after review (2026-12-21)

The Tech Lead browsed the remaining open contexts and agreed the print is right (status "accepted: follows print" in the table: tall for ဒ္ဓ, ပ္ပ, ဂ္ဂ,
kinzi င်္ခ/င်္ဂ and their ေ forms; short for ဓ, န္ဓ and every other stack in §3). I repeated the check: plain ဓ cards, including the ones where the glyph
check disagreed with the OCR, are visibly the short rounded sign. The confident glyph calls agree with the OCR majority at 90% or more in 58 of the 65 open contexts
with 30 or more examples. The weakest are မ္ဘ (77%, 76% with ေ), မ္ဗေ, kinzi င်္ခ/င်္ဂ and လ္လေ (86 to 88%); in those the OCR majority was short or tall without
exception, so the gap is the glyph check's, not a split in the print. The review was by sampling a few examples per group, not every glyph; no per-item confirmations are saved.
