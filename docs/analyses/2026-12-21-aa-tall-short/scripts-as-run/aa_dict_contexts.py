"""Count tall/short aa by context in modern Myanmar-authored Pali dictionaries (independent of the scans and of VRI).

Reads the winmetta pali-myanmar-dictionaries v0.3.0 release (read only, zstd streams) and writes
data/aa-evidence/dict-contexts.json. Burmese prose (definitions) and headwords are counted separately: headwords
may come from VRI/CST-derived data, prose is written by Myanmar authors.
Run: uv run python scripts/aa_dict_contexts.py
"""

import collections
import json
import subprocess

from winmetta_myanmar_ocr.aa_evidence import OUT, find_targets
from winmetta_myanmar_ocr.paths import WORKSPACE

REL = WORKSPACE / "pali-myanmar-dictionaries/dist/release-v0.3.0"
BOOKS = ["sutethana-thayokpya", "pitaka-thayokson", "pali-abhidhana-chok", "pitaka-lamnyun", "pitaka-vatthu-lamnyun", "dhatuattha-pankone", "pali-dhatu-abhidhana"]


def ctx_key(c):
    return f"{c['kind']}:{c['head']}{c['medials']}" + ("+ေ" if c["e"] else "")


def main():
    tab = {"prose": collections.defaultdict(collections.Counter), "headword": collections.defaultdict(collections.Counter)}
    ex = collections.defaultdict(collections.Counter)
    for b in BOOKS:
        p = subprocess.Popen(["zstd", "-dc", str(REL / f"{b}.jsonl.zst")], stdout=subprocess.PIPE, text=True, encoding="utf-8")
        for line in p.stdout:
            r = json.loads(line)
            for field, kind in (("definition_text", "prose"), ("headword", "headword")):
                t = r.get(field) or ""
                for k, h, c in find_targets(t):
                    tab[kind][ctx_key(c)][c["cst"]] += 1
                    if len(ex[kind + "|" + ctx_key(c) + "|" + c["cst"]]) < 3:
                        a = t.rfind(" ", 0, k) + 1
                        e = t.find(" ", k)
                        ex[kind + "|" + ctx_key(c) + "|" + c["cst"]][t[a : e if e >= 0 else len(t)]] += 1
        p.wait()
    out = {k: {c: {"tall": v["\u102b"], "short": v["\u102c"]} for c, v in d.items()} for k, d in tab.items()}
    out["examples"] = {k: list(v) for k, v in ex.items()}
    (OUT / "dict-contexts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for kind in ("prose", "headword"):
        print(kind)
        for c, v in sorted(out[kind].items(), key=lambda kv: -(kv[1]["tall"] + kv[1]["short"]))[:45]:
            print(f"  {c:22} tall {v['tall']:6} short {v['short']:6}")


if __name__ == "__main__":
    main()
