"""Command line: report | apply | changes | check.  Never writes inside the input folder."""
import argparse
import sys
from pathlib import Path

from . import core


def files(src):
    return sorted(Path(src).glob("*.xml"))


def cmd_report(a):
    stats, unm = core.tally(files(a.src), a.include_provisional, include_inferred=a.include_inferred)
    print(f"{'context':<22}{'status':<12}{'tall':>9}{'short':>9}{'change':>9}  example")
    tot = 0
    for label, s in sorted(stats.items(), key=lambda kv: -(kv[1]['tall'] + kv[1]['short'])):
        tot += s["change"]
        ex = s["ex"][0] if s["ex"] else ""
        print(f"{label:<22}{(s['status'] or 'no rule'):<12}{s['tall']:>9}{s['short']:>9}{s['change']:>9}  {ex}")
    print(f"total changes: {tot}; aa outside any recognised cluster (untouched): {unm}")


def cmd_changes(a):
    out = open(a.out, "w", encoding="utf-8", newline="\n") if a.out else sys.stdout
    out.write("file\tutf16_unit_offset\tparagraph\tcontext\told\tnew\tstatus\n")
    for p in files(a.src):
        text, _, _ = core.read_text(p)
        for off, label, old, new, status in core.correct(text, a.include_provisional, a.include_inferred)[1]:
            out.write(f"{p.name}\t{off}\t{core.para_ref(text, off)}\t{label}\tU+{ord(old):04X}\tU+{ord(new):04X}\t{status}\n")


def cmd_apply(a):
    src, dst = Path(a.src).resolve(), Path(a.out).resolve()
    if dst == src or src in dst.parents:
        sys.exit("refusing to write inside the source folder")
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in files(src):
        text, enc, bom = core.read_text(p)
        new, ch = core.correct(text, a.include_provisional, a.include_inferred)
        assert len(new) == len(text)
        (dst / p.name).write_bytes(core.write_bytes(new, enc, bom))
        n += len(ch)
    print(f"wrote {len(files(src))} files to {dst}; {n} aa changed")


def cmd_check(a):
    """Idempotency: applying the rules to an already corrected folder changes nothing."""
    bad = 0
    for p in files(a.src):
        text, _, _ = core.read_text(p)
        bad += len(core.correct(text, a.include_provisional, a.include_inferred)[1])
    print(f"{bad} remaining changes")
    sys.exit(1 if bad else 0)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vri_aa_fix")
    sub = ap.add_subparsers(required=True)
    for name, fn in (("report", cmd_report), ("changes", cmd_changes), ("apply", cmd_apply), ("check", cmd_check)):
        sp = sub.add_parser(name)
        sp.add_argument("src", help="folder of UTF-16 *.xml (read only)")
        sp.add_argument("--include-provisional", action="store_true")
        sp.add_argument("--include-inferred", action="store_true", help="also apply the top-letter rule to stacks and kinzi with no explicit rule")
        if name == "apply":
            sp.add_argument("out", help="NEW folder outside src")
        if name == "changes":
            sp.add_argument("--out")
        sp.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
