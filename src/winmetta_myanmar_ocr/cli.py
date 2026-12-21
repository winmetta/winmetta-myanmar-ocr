"""Command line: fetch the models, build the corpus and images, run tesseract, report."""

import argparse

from . import align, corpus, label, models, real, render, report, run, synth
from .fonts import FONTS


def main() -> None:
    ap = argparse.ArgumentParser(prog="winmetta-myanmar-ocr", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch", help="download the six official Tesseract Burmese models, pinned and checksummed")
    c = sub.add_parser("corpus", help="sample the ground-truth text (seeded)")
    c.add_argument("--lines", type=int, default=30, help="lines per genre (default 30)")
    c.add_argument("--paragraphs", type=int, default=4, help="paragraphs per genre (default 4)")
    r = sub.add_parser("render", help="draw the corpus in every font and write the manifest")
    r.add_argument("--fonts", nargs="*", help="font ids to use (default: all)")
    n = sub.add_parser("run", help="run every model on every image (resumable)")
    n.add_argument("--workers", type=int)
    n.add_argument("--limit", type=int, help="only the first N images (smoke test)")
    n.add_argument("--models", nargs="*", help="model ids such as best:mya")
    sub.add_parser("report", help="score the results and write data/results/summary.md")
    sub.add_parser("import-real", help="cut real pages from the PDFs in data/real-src/ into data/real/")
    sub.add_parser("align-cst", help="truth for scanned Pali pages by aligning the draft with the CST text (automatic)")
    sy = sub.add_parser("synth", help="synthetic training lines for line-level recognizers (PyLaia) under data/pylaia/")
    sy.add_argument("--train", type=int, default=6000)
    sy.add_argument("--val", type=int, default=300)
    sub.add_parser("real-test", help="prepare the real test lines for a line-level recognizer")
    sub.add_parser("real-status", help="show which real pages still need a human-corrected NAME.txt")
    sub.add_parser("label-prepare", help="detect lines on the scan pages, draft them with Tesseract and PyLaia, build the labeling queue")
    sub.add_parser("label-serve", help="run the local labeling page on http://127.0.0.1:6030 (loopback only)")
    sub.add_parser("label-stop", help="stop the labeling server this tool started")
    sub.add_parser("label-export", help="write the human-verified lines in PyLaia format, split into train and test")
    sub.add_parser("fonts", help="list the fonts used")
    a = ap.parse_args()
    if a.cmd == "fetch":
        models.fetch()
    elif a.cmd == "corpus":
        corpus.build(a.lines, a.paragraphs)
    elif a.cmd == "render":
        render.build([f for f in FONTS if not a.fonts or f.id in a.fonts])
    elif a.cmd == "run":
        run.run(a.workers, a.limit, a.models)
    elif a.cmd == "report":
        print(report.build())
    elif a.cmd == "import-real":
        real.import_all()
    elif a.cmd == "align-cst":
        align.import_aligned()
    elif a.cmd == "synth":
        synth.build(a.train, a.val)
    elif a.cmd == "real-test":
        synth.real_test_table()
    elif a.cmd == "real-status":
        real.status()
    elif a.cmd == "label-prepare":
        label.prepare()
    elif a.cmd == "label-serve":
        label.serve()
    elif a.cmd == "label-stop":
        label.stop()
    elif a.cmd == "label-export":
        label.export()
    elif a.cmd == "fonts":
        for f in FONTS:
            print(f"{f.id:18} {f.kind:10} {'ok' if f.file.exists() else 'MISSING'} {f.path}")
