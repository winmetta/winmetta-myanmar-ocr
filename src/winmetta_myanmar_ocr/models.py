"""The official Tesseract Burmese models: three repositories x two files, each pinned to a commit.

Files are downloaded once into data/models/<repo>/ (mirroring the repository layout, so
`--tessdata-dir data/models/<repo> -l script/Myanmar` works) and checked against models.lock.json.
"""

import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .paths import MODELS_DIR, ROOT

# Commits checked on 2026-12-20. All three repositories are Apache-2.0.
REPOS = {
    "tessdata": "ced78752cc61322fb554c280d13360b35b8684e4",
    "tessdata_fast": "87416418657359cb625c412a48b6e1d6d41c29bd",
    "tessdata_best": "e12c65a915945e4c28e237a9b52bc4a8f39a0cec",
}
SHORT = {"tessdata": "std", "tessdata_fast": "fast", "tessdata_best": "best"}
LANGS = ("mya", "script/Myanmar")
LOCK = ROOT / "models.lock.json"


@dataclass(frozen=True)
class Model:
    repo: str
    lang: str  # "mya" or "script/Myanmar"

    @property
    def id(self) -> str:
        return f"{SHORT[self.repo]}:{self.lang}"

    @property
    def tessdata_dir(self) -> Path:
        return MODELS_DIR / self.repo

    @property
    def file(self) -> Path:
        return self.tessdata_dir / f"{self.lang}.traineddata"


def all_models() -> list[Model]:
    return [Model(r, lang) for r in REPOS for lang in LANGS]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def fetch() -> None:
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for m in all_models():
        key = f"{m.repo}@{REPOS[m.repo]}/{m.lang}.traineddata"
        if not m.file.exists():
            url = f"https://raw.githubusercontent.com/tesseract-ocr/{m.repo}/{REPOS[m.repo]}/{m.lang}.traineddata"
            m.file.parent.mkdir(parents=True, exist_ok=True)
            print(f"download {url}")
            # curl uses the system certificate store; the python.org Python here has none.
            subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", str(m.file), url], check=True)
        digest = _sha256(m.file)
        if key in lock and lock[key] != digest:
            raise SystemExit(f"checksum mismatch for {key}: {digest} != {lock[key]}")
        lock[key] = digest
        print(f"ok {m.id:22} {m.file.stat().st_size / 1e6:6.1f} MB  {digest[:12]}")
    LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
