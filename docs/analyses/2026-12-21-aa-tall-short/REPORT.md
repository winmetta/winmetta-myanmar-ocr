# Tall ါ and short ာ in the printed Pāḷi Tipiṭaka, compared with the VRI Myanmar text

Date of the analysis: 2026-12-21. Written by Win Metta, a volunteer nonprofit that teaches Theravāda meditation and Pāḷi.

## Summary

The VRI Myanmar-script text (`tipitaka-xml/mymr`, commit `25335020`) and the printed Sixth Synod edition choose differently between
tall ါ (U+102B) and short ာ (U+102C) in several contexts. In print the choice follows the **top consonant** of a cluster: tall when
it is ခ ဂ င ဒ ပ ဝ, short otherwise. The VRI text follows the **last letter** of a cluster, and has no rule for plain ဒ.
That matches what the converter `conversion scripts/Deva2Mymr.cs` (lines 235-253) does: it turns ာ into ါ after ခ ဂ ပ ဝ wherever they occur,
including at the bottom of a stack, and after ဒ္ဓ.

Contexts where print and the VRI text differ, with our reading of the print:

| Context | Example | VRI text | Print |
|---|---|---|---|
| plain ဒ, ဒေ | ဒါ, ဒေါ် | short | **tall** |
| stack ဒ္ဒ, ဒ္ဒေ | သဒ္ဒါ | short | **tall** |
| medial ဒွ, ခွ, ဝှ | ဒွါရ, ခွါ, ဇိဝှါ | short | **tall** |
| stack ပ္ဖ, ဂ္ဃ | | short | **tall** (few examples) |
| stack က္ခ, က္ခေ | သိက္ခာ | tall | **short** |
| stack မ္ပ | | tall | **short** |

Where they agree there is nothing to change (§3). Everything here is a lead based on OCR of a sample, not a proof: see the limits in §5.

## 1. What we did

- **Sample.** 4,196 pages from 77 scan volumes, two scan families that both reproduce the Sixth Synod print: 39 volumes from the KBRL Sixth Synod
  set and 38 from the DhammaDownload 2010 set (one 2010 volume is unreadable). The sample is seeded (`aa_evidence.SEED`), in two passes of
  30 and 35 pages per volume.
- **Reading.** Each page was read with Tesseract 5.5.4 (`best:mya`) and aligned line by line with the VRI text. Every ါ/ာ sign in the aligned text was
  recorded with its context (plain, stacked, kinzi, medials, ေ), the VRI spelling, the OCR reading at that spot, and whether the letter before the
  sign also matched ("anchored"). Result: **298,293 signs (287,458 anchored)**, about 161,000 from KBRL and 138,000 from DhammaDownload.
- **Glyph check.** A small logistic regression on the pixels of the sign itself, trained per scan family only on settled control syllables (plain
  ခ ဂ ပ ဝ tall; plain က တ မ န ရ သ လ ယ short), never on a context under study. Held-out accuracy: 96.2% (KBRL) and 91.1% (DhammaDownload).
- **Dictionaries.** The same context counts in seven modern Myanmar-authored Pāḷi dictionaries (`pali-myanmar-dictionaries` v0.3.0), as a rough
  third witness for Burmese prose spelling.
- **Review.** A person went through a few examples of every context on a review page (the sign boxed in red, with tall, short and unclear buttons)
  and confirmed the readings per group. Individual signs were not all checked, and no per-item confirmations were saved.

The scans are image-only PDFs with non-commercial access, so they and the page crops are not published. The counts, the code as run and the
review pages are in this folder (see its `README.md`).

## 2. Where print and the VRI text differ

Counts: "print" is OCR tall / short of anchored signs; "glyph check" is tall / short / unsure; "VRI text" is how many places in the VRI text have that context: a bare number is over all 217 files (root texts, commentaries and subcommentaries), "in the root texts" only the root texts.

| Context | Print (OCR tall / short, n anchored) | VRI text | Dictionaries (prose tall / short) | Note |
|---|---|---|---|---|
| plain ဒ | tall 4,864 of 4,959 | short (149,498 places) | | both scan families 100% tall |
| plain ဒေ | tall 1,201 of 1,229 | short (34,898) | | |
| ဒ္ဒ, ဒ္ဒေ | tall 46 / 0 of 46 (ေ 12 / 0 of 13) | short (2,136 + 1,025 with ေ in the root texts) | 436 / 1; 80 / 0 | same pattern as plain ဒ |
| ဒွ | tall 112 / 2 of 235 | short | 256 / 0 | contradicts "short after any medial"; ဒြ and ဂြ stay short |
| ခွ | tall 40 / 0 of 46 | short | 73 / 193 | modern Burmese prose mostly short; print tall |
| ဝှ | tall 47 / 0 of 55 | short | 164 / 24 | |
| ပ္ဖ | tall 28 / 0 of 31 | short (332) | 16 / 18 | small n; dictionaries mixed |
| ဂ္ဃ | no anchored sample (12 unanchored, all tall) | short (283, plus 121 with ေ) | 57 / 1 | weak: not tested properly |
| က္ခ | short 2,008 of 2,020 | tall (43,718) | | |
| က္ခေ | short 305 of 306 | tall (8,136) | | |
| မ္ပ | short 103 / 1 of 124 | tall (1,086 in the root texts) | 18 / 76 (short majority) | |

## 3. Where print and the VRI text agree

| Context | Print (tall / short, n anchored) | Glyph check | VRI | Dictionaries | Result |
|---|---|---|---|---|---|
| plain ခ ဂ ပ ဝ (± ေ) | 100% tall in both scan families | | tall | | tall |
| ဒ္ဓ | 1,104 / 0 of 1,124 | 941 / 52 / 131 | tall | 854 / 0 | tall |
| ဒ္ဓေ (ဒ္ဓေါ) | 347 / 0, 131 other, of 478 | 411 / 32 / 35 | tall | 70 / 0 | tall (ေါ) |
| န္ဓ | 0 / 1,151 of 1,163 | 80 / 872 / 211 | short | 0 / 1,054 | short |
| န္ဓေ (န္ဓော) | 0 / 584 of 587 | 23 / 511 / 53 | short | 0 / 77 | short (ော) |
| plain ဓ, ဓေ | 0 / 2,973 of 3,019; ဓေ 0 / 641 of 660 | 63 / 2,594 / 362 | short | 177 / 6,381 | short, never tall in print |
| ပ္ပ, ပ္ပေ | 1,032 / 0 of 1,034 (ေ 132 / 0) | 711 / 40 / 283 | tall | 422 / 96 (mixed) | tall |
| ဂ္ဂ, ဂ္ဂေ | 528 / 0 of 535 (ေ 421 / 0) | 426 / 18 / 91 | tall | 96 / 0 | tall |
| kinzi င်္ခ, င်္ဂ (± ေ) | 1,270 / 0 of 1,282; 223 / 0 of 241 | 849 / 128 / 305; 158 / 22 / 61 | tall | 689 / 0; 866 / 0 | tall |
| kinzi င်္ဃ, င်္က | short: 0 tall of 207 + 297; 81 + 44 | mostly short | short | 0 / 85; 0 / 241 | short |
| တ္တ န္န စ္စ ဇ္ဇ သ္မ ဗ္ဗ ဗ္ဘ စ္ဆ န္တ မ္မ ဋ္ဌ တ္ထ က္က (± ေ) | 0 tall in every one (thousands of examples) | short | short | all short | short |

In ေ forms, tall contexts take ေါ and short contexts take ော in every context we tested.

## 4. Not tested

- **ဈ, ဇ္ဈ, ဏ္ဏ, ဋ္ဋ, ဍ္ဍ, င်္ချ:** Tesseract misreads the letter before the sign, so there are almost no anchored samples. The unanchored examples
  read short (ဇ္ဈ 476 short of 632, ဏ္ဏ 227 of 230), consistent with the VRI text.
- **မ္ဓ, ယ္ဓ, ရ္ဓ** occur in none of the 217 books. Other stacks ending in ဓ (ဏ္ဓ 32 times; ဂ္ဓ, င်္ဓ, ဉ္ဓ, တ္ဓ once or twice) are all short in the VRI text.
- **Plain င** before an aa sign occurs in no Tipiṭaka root text, only in commentaries (41 places, all short in the VRI text), so the Pāḷi scans cannot
  test it. In Burmese prose the evidence is one-sided: no short ငာ in about 515 OCR readings across three books, and about 1,000 tall readings in
  four more books (`../2026-12-21-nga-burmese-prose/`). The dictionaries write it tall 2,556 to 0.
- **Rare stacks** (ဇ္ဂ, က္ဂ, လ္ဂ and similar) have too few readings for any claim.
- **Commentaries and Burmese prose** are outside the scans used here.

## 5. Limits

- OCR and the glyph check look at the same pixels, and the glyph check was trained on controls that Tesseract also read, so their agreement is not
  independent proof. The confident glyph calls agree with the OCR majority at 90% or more in 58 of the 65 open contexts with 30 or more examples.
- Both scan families come from the same Sixth Synod print tradition, so their agreement is weaker evidence than it looks. This study shows what that print does, not what other editions do.
- Alignment keeps only lines at least 70% similar to the OCR, which favours what Tesseract reads well.
- Human review was by sampling, not every sign.
- The Myanmar Language Commission's spelling dictionary (1978) is the standard reference for Burmese spelling. We could not read it, and we do not know whether it covers Pāḷi stacks.

## 6. Other sources

- **Burmese orthography notes** ([r12a](https://r12a.github.io/scripts/mymr/my.html)) give tall ါ after ပ ဒ ခ ဂ င ဝ (for example ပေါင်) and say they do not cover Pāḷi.
  Unicode chapter 16 (§16.3.1) says both signs write the same vowel and the choice follows visual context, with no consonant list.
  We found no published rule for stacks; the print is the evidence we have.
- **Myanmar-authored dictionaries** are a fairly independent witness for modern Burmese prose; their Pāḷi headwords may derive from VRI-based data.
- **tipitakapali.org** shows Myanmar script that appears to be generated from the VRI text by a converter, so we did not count it as evidence of print.
- A third-party AI model's claims about specific spellings were tested against the print and not used as evidence: see `hypotheses.md`.

## 7. Spelling decisions Win Metta made on this basis

These are our choices for Win Metta's own tools, not claims about VRI:

- Tall: plain ခ ဂ ဒ ပ ဝ and ငါ; ဒွ ခွ ဝှ; stacks whose top letter is ခ ဂ င ဒ ပ ဝ (ဒ္ဓ ပ္ပ ဂ္ဂ ဒ္ဒ ပ္ဖ ဂ္ဃ and kinzi င်္ခ င်္ဂ).
- Short: stacks က္ခ and မ္ပ and all other stacks, plain ဓ, and every other consonant. Kinzi follows the consonant under the mark (င်္က င်္ဃ short).
- Burmese words can be exceptions. For example အဓိပ္ပာယ် and ဆုတ်ခွာ keep the short sign in everyday Burmese.

Plain ဒ and က္ခ were decided before the print evidence was collected; the print agreed. Plain င was decided without a print check.
The rule tables live in `tools/vri-aa-fix/vri_aa_fix/rules.py`, and Win Metta's other repositories carry the same rule
(winmetta/mlr#20, winmetta/agent-skills#41, winmetta/winmetta-pali-script#4).

## 8. Using the VRI text

We keep a corrected copy of the VRI text on our own machines only, for aligning scans. VRI allows non-commercial use with attribution but gives no right
to redistribute modified text, so we do not publish it. This repository holds the code and the counts, not the corrected text.
