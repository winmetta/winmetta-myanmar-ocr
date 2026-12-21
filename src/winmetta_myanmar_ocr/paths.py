"""Where things live. Sibling checkouts in the Win Metta workspace are found by default;
override each with an environment variable when they are elsewhere."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def _env_path(name: str, default: Path) -> Path:
    return Path(os.environ.get(name, default)).expanduser()


# Checkout of winmetta-platform (its packages/myanmar-convert does the Unicode <-> legacy conversion).
PLATFORM = _env_path("WINMETTA_PLATFORM", WORKSPACE / "winmetta-platform")
# Checkout of myanmar-burmese-legacy-fonts (Zawgyi, Win Innwa and Unicode font files).
LEGACY_FONTS = _env_path("WINMETTA_LEGACY_FONTS", WORKSPACE / "myanmar-burmese-legacy-fonts")
# The Myanmar-script directory of a VipassanaTech/tipitaka-xml checkout (Pali in Myanmar script), as VRI wrote it.
CST_MYMR_RAW = _env_path("TIPITAKA_XML_MYMR", WORKSPACE / "tipitaka-xml" / "mymr")
# Local copy with the tall/short aa corrections applied (built by `just vri-fixed`, tools/vri-aa-fix; never published,
# VRI's licence does not allow redistribution). Used as ground truth by default when it exists; the analysis of
# VRI versus print (aa_evidence.py) must keep using CST_MYMR_RAW.
CST_MYMR_FIXED = _env_path("TIPITAKA_XML_MYMR_FIXED", Path(__file__).resolve().parents[2] / "data" / "vri-mymr-aa-fixed")
CST_MYMR = CST_MYMR_FIXED if CST_MYMR_FIXED.is_dir() else CST_MYMR_RAW
# The tesseract binary.
TESSERACT = os.environ.get("TESSERACT", "tesseract")

# Everything generated lives under data/ (git-ignored): models, corpus, images, results.
DATA = ROOT / "data"
MODELS_DIR = DATA / "models"
CORPUS_DIR = DATA / "corpus"
IMAGES_DIR = DATA / "images"
RESULTS_DIR = DATA / "results"
REAL_DIR = DATA / "real"  # optional real scans: NAME.png + NAME.txt (Unicode ground truth)
