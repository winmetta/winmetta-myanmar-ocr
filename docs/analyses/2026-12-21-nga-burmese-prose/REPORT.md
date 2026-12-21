# Plain င + aa sign in Burmese prose: print evidence (2026-12-21)

**Nothing in this report is confirmed by a person (0 of the review-pack items have been looked at).** Counts come from a Tesseract reading plus a glyph check on
the same crops; they are hints until someone confirms them in the pack. Evidence only: the Tech Lead decides.

## 0. Decisions by the Tech Lead after reading this report (2026-12-21)

These are decisions, not evidence from the print; the evidence below is unchanged.

- **ငါ, ငါး, ငါ့:** tall (decided earlier; the print supports it).
- **Medial ှ:** `ငှာ` (short) is the default spelling, and `ငှါ` (tall) is accepted as an exception. The old print mixes both (section 3).
- **Medial ြ:** `ငြာ` and `ငြား` are short (the print agrees, 130 of 130 by OCR).
- **ဆုတ်ခွာ** (short ာ after ခွ) is correct and is an exception to the tall ခွ rule where needed. The one Kachin example the OCR read short is therefore consistent with this.

Other repos (mlr, the burmese-pali-orthography skill, the VRI correction tool, the Pali converter) have not been changed by this session; passing these decisions on is the Tech Lead's call.

## 1. Answer in one paragraph

Where the print shows a plain င followed by an aa sign, it shows the **tall** ါ: no printed plain ငာ was found. In the one book with enough examples
(`nissaya-parajika`, an old-style print) the OCR read ငါ 162, ငါး 79, ငါ့ 21 times, tall in 258 of 262 (the other four are probably misreadings, listed below);
in the modern-typeset `prose-kachin-towns` there are only 4 (3 ငါး, 1 ငါ), all tall. The poetry book's text layer has 249 tall and 0 short.
Reading crops by eye (my own look at about 40, not a confirmation) the tall sign is clearly drawn in the typical cases. So the print supports tall ငါ, but the
sample was **one old print, one small modern print and one typist's text layer**; the four extra books added later (section 9) agree: modern prints write ငါး 42 and 132 times tall, and ငှာ short, with no printed short plain ငာ. A person should still look at the pack.

## 2. What was read

| Book | Kind | Pages OCR'd | aa signs read | Typeface |
|---|---|---|---|---|
| `nissaya-parajika` | scan, Pali nissaya with Burmese translation | 396 of 396 | 34,019 | old-style print (heavy, low-resolution, many marks around letters); tall ါ is a thick vertical bar with a hook, short ာ a rounded sign. Pali and Burmese are mixed on every page |
| `prose-kachin-towns` | scan, Burmese prose, 38 pages | 38 of 38 | 2,107 | modern digital typeface (light, clean, Pyidaungsu-like); tall ါ is a thin vertical stroke with a hook |
| `poetry-ngwe-taye` | born-digital PDF, Zawgyi text layer | 277 pages of text | 249 words with plain င + aa | Zawgyi-One font (modern digital) |

Run time: 20 pages in 9 s, all 414 pages in about 2.8 minutes (8 processes, `OMP_THREAD_LIMIT=1`).
Glyph check accuracy on held-out control pages: nissaya 93.2% (97% when confident), Kachin 90.5% (97% when confident). Its boxes miss the sign on some
examples: in a 12-example sample of nissaya ငါ where the glyph check said "short" while the OCR said tall, 10 had the box on the neighbouring letter, not on the
sign. So a glyph "short" on a plain-င example is mostly a box error, which is why the pack lists disagreements first.

## 3. Plain င + aa: counts (OCR reading; glyph check; person 0)

"found" = examples the OCR read as plain င (no virama or kinzi before it) with an aa sign. Aa is shown as ⟨aa⟩. Full table: [evidence-data/counts-nga.md](evidence-data/counts-nga.md).

| Context | Book | Found | OCR tall / short | Glyph tall / short / unsure | Person confirmed |
|---|---|---|---|---|---|
| ငါ (⟨aa⟩ = ါ) | nissaya-parajika | 162 | 159 / 3 | 116 / 13 / 33 | 0 |
| ငါ | prose-kachin-towns | 1 | 1 / 0 | 0 / 0 / 1 | 0 |
| ငါး | nissaya-parajika | 79 | 78 / 1 | 66 / 2 / 11 | 0 |
| ငါး | prose-kachin-towns | 3 | 3 / 0 | 3 / 0 / 0 | 0 |
| ငါ့ | nissaya-parajika | 21 | 21 / 0 | 9 / 0 / 12 | 0 |
| ငေါ / ငော | nissaya-parajika | 1 (ငော) | 0 / 1 | 0 / 1 / 0 | 0 |
| ငေါ (text layer) | poetry-ngwe-taye | 2 | tall in the text layer | n/a | 0 |
| ငါ, ငါ့, ငါး (text layer) | poetry-ngwe-taye | 147, 93, 7 | tall in all 247; short in none | n/a | 0 |
| ငာ (short, no medial) | nissaya-parajika | 4 | 0 / 4 | see pack | 0 |
| ငှါ / ငှာ (with ှ) | nissaya-parajika | 16 | 9 / 7 | 8 / 4 / 4 | 0 |
| ငြာ, ငြား (with ြ) | nissaya-parajika | 128 | 0 / 128 | 8 / 103 / 16 | 0 |
| ငြာ (with ြ) | prose-kachin-towns | 2 | 0 / 2 | 0 / 2 / 0 | 0 |

Notes:

- **ငါ, ငါး, ငါ့ have a tall reading in 258 of 262 nissaya examples and every Kachin and poetry example.** The 4 short readings of plain ငာ are in
  words that look like misreadings (their contexts are in the pack, group "ငာ"): a person should confirm; if any are real they would be a printed short form.
- **ငေါ / ငော with ေ:** almost no examples (the OCR gave one ငော in the nissaya in a Pali-looking word; the poetry text layer has 2 ငေါ, tall). Too few to say anything.
- **ငှာ / ငှါ (medial ှ) is mixed in the old print:** 9 tall and 7 short by OCR, and in the crops I looked at both shapes occur on the same page style (for example
  tall on pages 53, 72, 219, 257, 295, 362, short on 101, 119, 289, 343). The modern rule says short after a medial, and dictionaries have it 32 tall to 586 short
  (earlier analysis); this print writes tall ငှါ about as often as short. It is the likeliest "different form" in the prose.
- **ငြာ / ငြား (medial ြ) is short everywhere** (128 of 128 OCR, glyph 103 short of 127): consistent with the rule.
- Text layer versus print in the poetry book are two separate facts. Text layer: the code point after င is U+102B in all 249 words (Zawgyi, converted with
  `@winmetta/myanmar-convert`, which keeps U+102B and U+102C one-to-one; none of the 29 Zawgyi ငာ-like strings is plain: each has the ြ medial, ကြော်ငြာ type words). Printed: Zawgyi-One draws a
  separate glyph for each code point, so the page should show a tall sign; Tesseract read the word image as tall in 175 of the 249 words, short in 0, and could
  not read the rest. The poetry page in the pack lets a person look at the 249 word crops.

## 4. Does the print support tall ငါ?

Yes, on the evidence available: 0 printed short examples among about 515 candidate readings across three books (two scans, one text layer), against about 510 tall.
The caveats are in section 6.

## 5. Other sources, as data (no text copied)

- **Dictionaries by Myanmar authors** (`pali-myanmar-dictionaries` v0.3.0, 7 books, counted in the earlier analysis, `../2026-12-21-aa-tall-short/data/dict-contexts.json`):
  plain င + aa in Burmese prose is tall 2,556, short 0; with ေ 6 tall, 0 short; Pali/Burmese headwords 318 tall, 0 short. With ှ: 32 tall, 586 short. With ြ: all short.
  These are typed text, not print, and each dictionary has its own licence (see that repo).
- **english-myanmar-dictionary-data** (winmetta, CC BY-SA 4.0): the Burmese is AI-generated and unreviewed, so it is not used as evidence.
- **tipitakapali.org and the winmetta-platform Pali dictionary mini app:** not fetched or counted in this run. The Pali root texts have no plain င + aa (earlier
  analysis), and the mini app's Burmese content is the dictionary data above, so no new fact is expected; say so if you want it checked live.
- **Established Burmese references** (for example the Myanmar Orthography and Myanmar-English Dictionary of the Myanmar Language Commission): not consulted here. Their wording should
  be read by a person with access; this report cannot cite them.

## 6. Exceptions to the modern rule seen in the prose scans

The rule: tall after ခ ဂ င ဒ ပ ဝ with no medial; short after medials, except the decided tall ဒွ ခွ ဝှ. Full list of every context where the OCR reading differs:
[evidence-data/deviations.md](evidence-data/deviations.md). Most are OCR errors or Pali words (the nissaya is mostly Pali with Burmese glosses). Items worth a person's look:

| Case | Book | Observation |
|---|---|---|
| ငှ + aa | nissaya | tall about as often as short (see above); a real old-print variant |
| စ + aa | nissaya, Kachin | OCR reads tall in 495 of 810 (nissaya) and 6 of 41 (Kachin). Mostly Pali words in the nissaya; in the Kachin prose the crops show a tall sign after a round letter that the OCR calls စ or ဓ (in the frame around place-name glosses, such as `…စါအဓိပ္ပာယ်`). The letter itself needs a person's look |
| ဓ + aa | nissaya, Kachin | tall in 160 of 279 (nissaya) and 10 of 12 (Kachin); the earlier analysis accepted tall ဓါ because it follows the print |
| ဇ + aa, ဌ + aa | nissaya | tall in 23% and 30%; mostly Pali words |
| ဂ + aa, ဒေ + aa | nissaya | short in 20% and 25%; OCR confusion with ဂ/ဒ is likely |
| ခွ + aa (ဆုတ်ခွာ type) | Kachin | one example read short by both the OCR and the glyph check; decided correct and an exception to tall ခွ (section 0) |
| ပ + aa short | both | 1% (12 nissaya, 2 Kachin); likely misreadings |

None of these is a printed Burmese word that contradicts the rule on its face; each needs the pack. The Pali-word cases are covered by the earlier analysis.

## 7. Are more books needed?

The four books in [download-request.md](download-request.md) were downloaded with the Tech Lead's yes (2026-12-21) and read: see section 9. More books are no longer needed for ငါ / ငါး; ငေါ / ငော stays rare everywhere (about 20 examples in all, almost all in noisy readings).

## 8. What a person should look at (in order)

1. Pack group **ငါ** (162 + 1 examples, disagreements first): are the signs tall?
2. Group **ငာ** (4) and **ငှ** (16): the only short readings, and the mixed ငှ.
3. Poetry page (249 word crops): printed shape for the 249 text-layer words.
4. Deviation pages for စ ဓ ခွ in the Kachin book (few, clean print).

Pack: `data/nga-prose/pack/index.html`, served on loopback port 6032 (see README).

## 9. Four more books (downloaded 2026-12-21, read the same way)

All four were OCR'd page by page (about 6 minutes in all, 8 processes) and the glyph check was trained per book. Two have a Unicode text layer, two a Win Innwa text layer
(converted with `@winmetta/myanmar-convert`, `scripts/nga_textlayer.py`; Win Innwa was never copied out). **Text layer = the typist's spelling; OCR + glyph = the printed shape.** The constitution and
`mhyaw-lin-chet` are bilingual (English text in Times-style type), and Tesseract's Myanmar model reads Latin letters as Myanmar letters, so English lines were marked from the PDF's own text layer and
dropped (`scripts/nga_english.py`, 3,283 English lines in the constitution, 989 in `mhyaw-lin-chet`); it missed some. In the Win Innwa books the converter also turns English text into Myanmar-looking noise,
so the **plain short readings in those two text layers (188 and 122) are noise, not spellings**: I looked at 16 of the constitution's remaining OCR "short" crops and all were English words (for example "Deputy", "Chapter")
or garbled marks, none a real short ငာ.

| Book | Kind | Pages | Typeface | Text layer: plain င + tall / short | OCR: ငါ, ငါး, ငါ့ tall / short | ငှာ vs ငှါ (OCR) |
|---|---|---|---|---|---|---|
| `shwe-gyin-nikaya` | Unicode text layer, history | 141 | modern digital | tall 49 (ငါး 41, ငါ 5, ငါ့ 3), short 0 (the 13 "short" are the ကြငာ = ကြေငြာ misordered ြ) | ငါး 42 / 0; ငါ 9 / 6 (the 6 are noise) | short 4, tall 0 |
| `sape-wutsan-3` | Unicode text layer, essays | 43 | modern digital | tall 148 (ငါး 121, ငါ 27), short 0 (the 5 are ြ misordered) | ငါး 132 / 0; ငါ 34 / 1 | short 3, tall 0 (text layer short 10, tall 0) |
| `constitution-2008` | Win Innwa text layer, Burmese and English | 424 | modern digital (Burmese in a clean text face) | tall 576 (ငါ 293, ငါ့ 268, ငါး 15) with 188 noisy shorts | ငါ 91 / 43, ငါး 15 / 13, ငါ့ 2 / 0 (the shorts are English or garbled) | short 9, tall 0 (text layer short 18, tall 0) |
| `mhyaw-lin-chet` | Win Innwa text layer, essays | 79 | modern digital | tall 223 (ငါ 118, ငါ့ 92, ငါး 14) with 122 noisy shorts | ငါ 122 / 8, ငါး 8 / 2, ငါ့ 2 / 0 | short 33, tall 1 (text layer short 37, tall 0) |

What this adds:

- **Tall ငါ / ငါး / ငါ့ again: no printed short plain ငာ** in any of the four books, and about 1,000 tall readings in the text layers against 0 real shorts.
- **The modern books write ငှာ short, not ငှါ:** 65 short against 1 tall by OCR (the one is probably a misreading) and 0 tall in all four text layers. Only the old `nissaya-parajika` print mixes both (9 tall, 7 short). That fits your decision (`ငှာ` default, `ငှါ` accepted as an exception).
- **ငြာ / ငြား is short** in all four books (OCR 0 tall of about 25).
- **ငေါ / ငော:** 14 OCR readings in the four books (constitution and `mhyaw-lin-chet`, 12 tall and 2 short by OCR); still too few and too noisy to conclude from them, and no person has looked at what words they are.
- Counts for every book and context are in [evidence-data/counts-nga.md](evidence-data/counts-nga.md), the text-layer counts in [evidence-data/textlayer.json](evidence-data/textlayer.json). Glyph-check held-out accuracy: constitution 91.5%, `mhyaw-lin-chet` 81.6% (lowest, 87.7% when confident), `shwe-gyin-nikaya` 94.3%, `sape-wutsan-3` 94.8%. Still 0 person-confirmed.
