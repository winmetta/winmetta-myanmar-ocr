"""Manifest entries for the line crops that scripts/kbrl_pilot.py writes to data/kbrl-pilot/.

The scan and the computer edition get their own font kinds, apart from each other and from the other real
lines, so clean typeset pages never raise the score of real print.
"""

import json

from .paths import DATA

PILOT_DIR = DATA / "kbrl-pilot"
FONT_KINDS = {"kbrl-scan": "kbrl-scan-pali", "kbrl-computer-edition": "computer-edition-pali"}


def entries() -> list[dict]:
    out = []
    for js in sorted(PILOT_DIR.glob("*.json")):
        meta = json.loads(js.read_text(encoding="utf-8"))
        source = meta.get("source", "kbrl-scan")  # sidecars written before `source` existed are all from the scan
        png = js.with_suffix(".png")
        out.append({"image_id": f"pilot__{png.stem}", "path": str(png.relative_to(DATA)), "item_id": png.stem, "kind": "line", "genre": "real",
                    "font": source, "font_kind": FONT_KINDS[source], "variant": "real", "psm": 7,
                    "truth_unicode": meta["truth_unicode"], "truth_legacy": "", "truth_source": meta["truth_source"]})
    return out
