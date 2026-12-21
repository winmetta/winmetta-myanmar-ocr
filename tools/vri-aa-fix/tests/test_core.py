import tempfile
import unittest
from pathlib import Path

from vri_aa_fix import core, cli

T, S = "\u102b", "\u102c"


def fix(s, prov=False):
    return core.correct(s, prov)[0]


class Rules(unittest.TestCase):
    def test_plain_dha_becomes_tall(self):
        self.assertEqual(fix("ဒာ ဒော"), f"ဒ{T} ဒေ{T}")

    def test_stack_kka_becomes_short(self):
        self.assertEqual(fix(f"သိက္ခ{T} ရုက္ခေ{T}"), f"သိက္ခ{S} ရုက္ခေ{S}")

    def test_modern_rule_conforming_text_unchanged(self):
        s = f"ခ{T} ဂေ{T} ပ{T} ဝ{T} က{S} မေ{S} ချ{S} ပြေ{S}"
        self.assertEqual(fix(s), s)

    def test_medial_forces_short(self):
        self.assertEqual(fix(f"ချ{T} ခြေ{T}"), f"ချ{S} ခြေ{S}")

    def test_accepted_stacks_and_kinzi_conform(self):
        s = f"ဒ္ဓ{T} န္ဓ{S} ပ္ပ{T} င်္ခ{T} တ္တ{S} ဂ္ဂ{T} င်္ဂေ{T} င်္ဃ{S} န္တေ{S}"
        self.assertEqual(fix(s), s)
        # wrong forms are corrected to the accepted ones
        self.assertEqual(fix(f"ဒ္ဓ{S} ပ္ပေ{S} င်္ခ{S} န္ဓ{T} ဓ{T}"), f"ဒ္ဓ{T} ပ္ပေ{T} င်္ခ{T} န္ဓ{S} ဓ{S}")

    def test_decided_stacks(self):
        self.assertEqual(fix(f"သဒ္ဒ{S} နိဒ္ဒေ{S} ပုပ္ဖ{S} ဂ္ဃေ{S}"), f"သဒ္ဒ{T} နိဒ္ဒေ{T} ပုပ္ဖ{T} ဂ္ဃေ{T}")
        self.assertEqual(fix(f"သမ္ပ{T} ကမ္ပေ{T}"), f"သမ္ပ{S} ကမ္ပေ{S}")

    def test_decided_medials_tall_others_short(self):
        self.assertEqual(fix(f"ဒွ{S} ခွ{S} ဇိဝှ{S}"), f"ဒွ{T} ခွ{T} ဇိဝှ{T}")
        s = f"ဒြ{S} ဂြ{S} ခြ{S} ပျ{S} ဝြ{S}"
        self.assertEqual(fix(s), s)
        self.assertEqual(fix(f"ဒြ{T} ပျ{T}"), f"ဒြ{S} ပျ{S}")

    def test_untested_and_unlisted_contexts_untouched(self):
        s = f"ဈ{S} ဇ္ဈ{S} ဏ္ဏ{T} ဋ္ဋ{T} ဇ္ဂ{T} က္ဂ{T} န္တွ{T} င်္ချ{T} ဝှေ{S}"
        out = fix(s)
        # all untouched except ဝှေ (decided tall with ေ)
        self.assertEqual(out, s.replace(f"ဝှေ{S}", f"ဝှေ{T}"))

    def test_plain_nga_tall_decided(self):
        self.assertEqual(fix("ငာ ငား"), f"င{T} င{T}း")

    def test_nga_medials(self):
        s = f"ငှ{T} ငှ{S} ငြ{S}"  # ငှါ and ငှာ both stay; ငြ short
        self.assertEqual(fix(s), s)
        self.assertEqual(fix(f"ငြ{T}"), f"ငြ{S}")

    def test_provisional_only_when_asked(self):
        self.assertEqual(fix("ငော"), "ငော")
        self.assertEqual(fix("ငော", True), f"ငေ{T}")

    def test_hsut_khwa_exception(self):
        self.assertEqual(fix(f"ဆုတ်ခွ{S}"), f"ဆုတ်ခွ{S}")
        self.assertEqual(fix(f"ခွ{S}"), f"ခွ{T}")

    def test_only_aa_code_units_change(self):
        s = "<p n=\"1\">ဒာ၊ ဒေါ ကာ</p>\r\n"
        new, ch = core.correct(s)
        self.assertEqual(len(new), len(s))
        diff = [(a, b) for a, b in zip(s, new) if a != b]
        self.assertTrue(all({a, b} == {T, S} for a, b in diff))
        self.assertEqual(len(diff), len(ch))

    def test_idempotent(self):
        s = f"ဒာ သိက္ခ{T} ဒေ{S} ခ{S}"
        once = fix(s, True)
        self.assertEqual(fix(once, True), once)

    def test_aa_after_aa_not_split(self):
        s = f"ဒ{S}{S}"  # not a cluster ending in a single aa; left alone
        self.assertEqual(fix(s), s)


class Inferred(unittest.TestCase):
    def test_top_letter_rule_off_by_default(self):
        s = f"ဇ္ဂ{T} ဒ္မ{S} ပ္လ{S}"
        self.assertEqual(core.correct(s)[0], s)
        self.assertEqual(core.correct(s, False, True)[0], f"ဇ္ဂ{S} ဒ္မ{T} ပ္လ{T}")

    def test_top_letter_never_overrides_explicit_rule(self):
        from vri_aa_fix import rules
        for label, (form, status, _) in rules.RULES.items():
            if label.startswith(("stack/", "kinzi/")):
                self.assertEqual(rules.top_letter_rule(label)[0], form, label)

    def test_unruled_contexts_never_touched_even_when_inferred(self):
        s = f"ဍ္ဍ{T} ဇ္ဈ{T} ဏ္ဏ{T} ဋ္ဋ{T} မ္ဓ{T} ယ္ဓ{T} ရ္ဓ{T}"
        self.assertEqual(core.correct(s, True, True)[0], s)

    def test_medial_stacks_not_inferred(self):
        s = f"န္တွ{T}"
        self.assertEqual(core.correct(s, True, True)[0], s)


class Files(unittest.TestCase):
    def test_roundtrip_bom_crlf_and_check(self):
        body = '<?xml version="1.0" encoding="UTF-16"?>\r\n<p>ဒာ သိက္ခါ</p>\r\n'
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d, "src"), Path(d, "out")
            src.mkdir()
            raw = b"\xff\xfe" + body.encode("utf-16-le")
            (src / "a.xml").write_bytes(raw)
            cli.main(["apply", str(src), str(out)])
            got = (out / "a.xml").read_bytes()
            self.assertEqual(got[:2], b"\xff\xfe")
            self.assertEqual(len(got), len(raw))
            expected = body.replace("ဒာ", f"ဒ{T}").replace(f"က္ခ{T}", f"က္ခ{S}")
            self.assertEqual(got, b"\xff\xfe" + expected.encode("utf-16-le"))
            cli.main(["apply", str(out), str(Path(d, "out2"))])
            self.assertEqual((Path(d, "out2") / "a.xml").read_bytes(), got)  # idempotent
            with self.assertRaises(SystemExit) as cm:
                cli.main(["check", str(src)])
            self.assertEqual(cm.exception.code, 1)
            with self.assertRaises(SystemExit) as cm:
                cli.main(["check", str(out)])
            self.assertEqual(cm.exception.code, 0)
            (src / "a.xml").read_bytes()  # source untouched
            self.assertEqual((src / "a.xml").read_bytes(), raw)

    def test_refuses_output_inside_source(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "s").mkdir()
            with self.assertRaises(SystemExit):
                cli.main(["apply", str(Path(d, "s")), str(Path(d, "s", "o"))])


if __name__ == "__main__":
    unittest.main()
