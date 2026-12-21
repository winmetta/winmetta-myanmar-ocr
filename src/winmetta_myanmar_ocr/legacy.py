"""Unicode <-> Zawgyi <-> Win Innwa conversion through winmetta-platform's converter (scripts/convert.mjs)."""

import json
import os
import subprocess

from .paths import PLATFORM, ROOT


def convert_batch(texts: list[str], src: str, dst: str) -> list[dict]:
    """Convert every text from `src` to `dst` (`unicode`, `zawgyi` or `win-innwa`).
    Returns [{"text": ..., "notes": [...]}, ...] in the same order."""
    if src == dst:
        return [{"text": t, "notes": []} for t in texts]
    if not (PLATFORM / "packages/myanmar-convert/src/index.ts").exists():
        raise SystemExit(f"winmetta-platform converter not found under {PLATFORM}; set WINMETTA_PLATFORM")
    proc = subprocess.run(
        ["node", str(ROOT / "scripts/convert.mjs")],
        input=json.dumps({"from": src, "to": dst, "texts": texts}, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "WINMETTA_PLATFORM": str(PLATFORM)},
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"converter failed:\n{proc.stderr}")
    return json.loads(proc.stdout)
