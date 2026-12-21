"""Score PyLaia decode output against real_truth.tsv with the repo's CER normalization.

Usage: score_pylaia.py DECODED.txt TRUTH.tsv
DECODED.txt has lines `id sym sym ...` (pylaia-htr-decode-ctc output).
"""
import sys
from collections import defaultdict

from rapidfuzz.distance import Levenshtein

from winmetta_myanmar_ocr.report import norm, norm_nopunct

decoded = {}
for line in open(sys.argv[1], encoding="utf-8"):
    parts = line.rstrip("\n").split(" ")
    decoded[parts[0]] = "".join(parts[1:])

tot = defaultdict(lambda: [0, 0, 0, 0])
for line in open(sys.argv[2], encoding="utf-8"):
    i, kind, truth = line.rstrip("\n").split("\t")
    out = decoded.get(i, "")
    for f_idx, f in enumerate((norm, norm_nopunct)):
        a, b = f(out), f(truth)
        tot[kind][2 * f_idx] += Levenshtein.distance(a, b)
        tot[kind][2 * f_idx + 1] += len(b)

for kind, (e1, n1, e2, n2) in sorted(tot.items()):
    print(f"{kind}: CER {100 * e1 / n1:.1f}% (ignoring punctuation {100 * e2 / n2:.1f}%), {n1} chars")
