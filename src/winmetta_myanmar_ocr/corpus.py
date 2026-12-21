"""Build the ground-truth text: Burmese prose from Win Metta's own posts and Pali in Myanmar script
from the Chattha Sangayana Tipitaka (VRI tipitaka-xml, `mymr`). Sampling is seeded, so the same
inputs always give the same corpus.

Items are either `line` (one line of 18-60 code points, drawn as one image) or `paragraph` (several
sentences, drawn as several lines on one image).
"""

import json
import random
import re
from pathlib import Path

from .paths import CORPUS_DIR, CST_MYMR, PLATFORM

SEED = 20261220
STRIP = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff\u2060"))
MYANMAR_LETTER = re.compile(r"[\u1000-\u109f]")
LINE_MIN, LINE_MAX = 18, 60
PARA_MIN, PARA_MAX = 220, 420


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(STRIP)).strip()


def mostly_myanmar(text: str) -> bool:
    chars = [c for c in text if not c.isspace()]
    return bool(chars) and sum(bool(MYANMAR_LETTER.match(c)) for c in chars) / len(chars) >= 0.97


def chunk(text: str, lo: int = LINE_MIN, hi: int = LINE_MAX) -> list[str]:
    """Cut a long text into lines of lo..hi code points, breaking only at spaces or after a sentence mark."""
    words = text.replace("။", "။ ").replace("၊", "၊ ").split()
    out, cur = [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if len(nxt) > hi and cur:
            out.append(cur)
            cur = w
        else:
            cur = nxt
    if cur:
        out.append(cur)
    return [c for c in out if lo <= len(c) <= hi]


def _markdown_text(raw: str) -> str:
    raw = re.sub(r"\A---\n.*?\n---\n", "", raw, flags=re.S)  # front matter
    raw = re.sub(r"```.*?```", " ", raw, flags=re.S)
    raw = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", raw)  # links, images
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = re.sub(r"^[#>*\-\s|]+", "", raw, flags=re.M)
    return raw.replace("*", "").replace("`", "").replace("_", " ")


def prose_paragraphs() -> list[tuple[str, str]]:
    """(source, paragraph) for every Burmese paragraph in the platform's posts and Burmese guides."""
    base = PLATFORM / "apps/web/src/content"
    files = sorted(base.glob("posts/*.md")) + sorted(base.glob("guides/my/*.md"))
    out = []
    for f in files:
        for block in _markdown_text(f.read_text(encoding="utf-8")).split("\n"):
            block = clean(block)
            if len(block) >= LINE_MIN and mostly_myanmar(block):
                out.append((f.name, block))
    return out


def pali_paragraphs(rng: random.Random, n_files: int = 24) -> list[tuple[str, str]]:
    """(source, paragraph) from a seeded sample of canonical (`*.mul.xml`) books."""
    files = sorted(CST_MYMR.glob("*.mul.xml"))
    out = []
    for f in rng.sample(files, min(n_files, len(files))):
        xml = f.read_bytes().decode("utf-16")
        for m in re.finditer(r"<p\b[^>]*>(.*?)</p>", xml, flags=re.S):
            text = clean(re.sub(r"<[^>]+>", " ", m.group(1)))
            if len(text) >= LINE_MIN and mostly_myanmar(text):
                out.append((f.name, text))
    return out


def build(lines_per_genre: int = 30, paragraphs_per_genre: int = 5) -> Path:
    rng = random.Random(SEED)
    sources = {"prose": prose_paragraphs(), "pali": pali_paragraphs(rng)}
    items = []
    for genre, paras in sources.items():
        if not paras:
            raise SystemExit(f"no {genre} text found; check the paths in paths.py")
        # Lines: chunks of any paragraph.
        pool = [(src, c) for src, p in paras for c in chunk(p)]
        for i, (src, text) in enumerate(rng.sample(pool, min(lines_per_genre, len(pool)))):
            items.append({"id": f"{genre}-line-{i:03d}", "kind": "line", "genre": genre, "source": src, "text": text})
        # Paragraphs: neighbouring sentences joined up to PARA_MAX.
        joined = []
        for src, p in paras:
            if len(p) >= PARA_MIN:
                joined.append((src, p if len(p) <= PARA_MAX else " ".join(chunk(p, 1, PARA_MAX)[0].split())))
        joined = [(s, t) for s, t in joined if PARA_MIN <= len(t) <= PARA_MAX]
        for i, (src, text) in enumerate(rng.sample(joined, min(paragraphs_per_genre, len(joined)))):
            items.append({"id": f"{genre}-para-{i:03d}", "kind": "paragraph", "genre": genre, "source": src, "text": text})
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    out = CORPUS_DIR / "items.jsonl"
    out.write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    by = {}
    for i in items:
        by[(i["genre"], i["kind"])] = by.get((i["genre"], i["kind"]), 0) + 1
    print(f"wrote {len(items)} items to {out}: {by}")
    return out


def load() -> list[dict]:
    path = CORPUS_DIR / "items.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
