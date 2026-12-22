"""Rule table for tall (U+102B) versus short (U+102C) aa in Myanmar-script Pāḷi.

Source of truth for the evidence: winmetta-myanmar-ocr/docs/analyses/2026-12-21-aa-tall-short/
(REPORT.md, evidence-table.md): printed Sixth Synod scans (KBRL and DhammaDownload) read by Tesseract
plus a glyph check, plus the Tech Lead's eye.  VRI/CST text is NOT evidence.

Every rule has a status:
  decided      the Tech Lead decided it (2026-12-21).
  settled      settled earlier, print 100% one way in both scan families, VRI agrees.
  accepted     "accepted: follows print": the Tech Lead reviewed the print and agreed.
  provisional  no or too little print evidence.  Off unless --include-provisional.
  inferred     the Tech Lead's top-letter rule (below) for a stack or kinzi with no explicit rule.
               Off unless --include-inferred.  Never changes a decided/accepted rule (checked).
A context with no rule is never changed (see UNRULED).

Context labels (core.context_label): plain/X, plain/Xေ, stack/X္Y, medial/Xျ, kinzi/X (after င်္) ...
"""

DECIDED, SETTLED, ACCEPTED, PROVISIONAL, INFERRED = "decided", "settled", "accepted", "provisional", "inferred"
TALL, SHORT = "tall", "short"
E_ = "\u1031"


def _both(label):
    """A context with and without ေ."""
    return (label, label + E_)


RULES = {}


def _add(labels, form, status, note):
    for lab in labels:
        for l in _both(lab):
            RULES[l] = (form, status, note)


# --- decided by the Tech Lead -------------------------------------------------------------
_add(["plain/ဒ"], TALL, DECIDED, "ဒါ ဒေါ်: print tall 4,864 of 4,959 (both families 100%); VRI short")
_add(["stack/က္ခ"], SHORT, DECIDED, "သိက္ခာ: print short 2,008 of 2,020; VRI tall")
_add(["medial/ဒွ", "medial/ခွ", "medial/ဝှ"], TALL, DECIDED, "ဒွါရ ခွါ ဇိဝှါ: print tall (small n); VRI short. ဒြ ဂြ and the other medials stay short")
_add(["stack/ဒ္ဒ", "stack/ပ္ဖ", "stack/ဂ္ဃ"], TALL, DECIDED, "print tall (ဂ္ဃ weak: 12 unanchored); VRI short")
_add(["stack/မ္ပ"], SHORT, DECIDED, "print short 103 of 124; VRI tall")

# --- settled earlier ------------------------------------------------------------------------
_add(["plain/ခ", "plain/ဂ", "plain/ပ", "plain/ဝ"], TALL, SETTLED, "print 100% tall in both families; VRI agrees")

# --- accepted: follows print ----------------------------------------------------------------
_add(["stack/ဒ္ဓ", "stack/ပ္ပ", "stack/ဂ္ဂ", "kinzi/ခ", "kinzi/ဂ"], TALL, ACCEPTED, "print tall; VRI agrees")
_add(["stack/န္ဓ", "plain/ဓ", "kinzi/ဃ", "kinzi/က"], SHORT, ACCEPTED, "print short; VRI agrees")
# Every other stack listed in REPORT §3 ("Where print and the VRI text agree") / evidence-table.md as "accepted: follows print" (short in print).
_add(["stack/" + x for x in (
    "က္က က္လ စ္စ စ္ဆ ဇ္ဇ ဉ္စ ဉ္ဇ ဋ္ဌ ဏ္ဌ ဏ္ဍ တ္တ တ္ထ န္တ န္ထ န္ဒ န္န ဗ္ဗ ဗ္ဘ မ္ဗ မ္ဘ မ္မ လ္လ သ္မ ဟ္မ ဍ္ဎ").split()],
     SHORT, ACCEPTED, "print short (0 tall in thousands of examples); VRI agrees")

# --- plain င (decided 2026-12-21: ငါ ငါး ငါ့ tall; print supports it, not yet confirmed by a person) ---
RULES["plain/င"] = (TALL, DECIDED, "ငါ ငါး ငါ့: Tech Lead decided tall; print 258 of 262 tall in one old print, plus ~1,000 tall and 0 short in 4 more books (text layers + OCR); none confirmed by a person; VRI has 41 short")

# --- provisional (off by default) ----------------------------------------------------------
RULES["plain/ငေ"] = (TALL, PROVISIONAL, "the same rule with ေ; one case in VRI, no print sample")

# Contexts the Tech Lead said to leave unchanged (not tested: Tesseract cannot anchor them) or that
# have no occurrences (မ္ဓ ယ္ဓ ရ္ဓ).  They are never touched, even by the default rules.
UNRULED = {
    # ငှာ (short) is the default but ငှါ (tall) is an accepted exception: never "correct" either (2026-12-21).
    "medial/ငှ", "medial/ငှေ",
    "plain/ဈ", "plain/ဈေ",
    *(l for s in ("ဇ္ဈ", "ဏ္ဏ", "ဋ္ဋ", "ဍ္ဍ") for l in _both("stack/" + s)),
    *(l for s in ("မ္ဓ", "ယ္ဓ", "ရ္ဓ") for l in _both("stack/" + s)),
}


def default_rule(label):
    """Generated rules: every other plain consonant and every other medial take the short form.
    Stacks and kinzi are never defaulted: only those listed above have a rule (a stack seen only in
    rare commentary words, such as ဇ္ဂ or လ္ဂ, has no print evidence and is left alone)."""
    if label in UNRULED:
        return None
    kind = label.partition("/")[0]
    if kind == "plain":
        return SHORT, SETTLED, "every other plain consonant: short (print 0% tall)"
    if kind == "medial":
        return SHORT, SETTLED, "any other medial: short"
    return None  # medial-stack, kinzi-stack: not decided, never touched


TOP_LETTER = "ခဂငပဝဒ"


def top_letter_rule(label):
    """Top-letter principle (Tech Lead, 2026-12-21): the aa sign suits the letter it sits next to.
    For a stack that is the TOP consonant (first letter), for kinzi the consonant under the kinzi.
    Tall after ခ ဂ င ဒ ပ ဝ, short otherwise.  Only stacks and kinzi without medials; used only
    where no explicit rule exists, and off by default."""
    kind, _, rest = label.partition("/")
    if kind not in ("stack", "kinzi") or not rest or label in UNRULED:
        return None
    form = TALL if rest[0] in TOP_LETTER else SHORT
    return form, INFERRED, f"top-letter rule: top consonant {rest[0]} -> {form}; no print sample of this context"


# Word exceptions: (label, text immediately before the cluster) -> leave unchanged.
# ဆုတ်ခွာ (short ာ after ခွ) is correct (Tech Lead, 2026-12-21); no such word is in the VRI Pāḷi text.
EXCEPTIONS = {"medial/ခွ": ("ဆုတ်",)}
