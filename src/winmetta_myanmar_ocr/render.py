"""Draw the corpus into images with Chrome (it shapes Burmese correctly; Pillow here has no HarfBuzz).

Every (item, font) pair is drawn once, clean. A second, scan-like variant is made from the clean image
with blur, resolution loss, skew, noise and JPEG compression, seeded per image so runs repeat exactly.
Items that a legacy encoding cannot express exactly (Win Innwa has no glyph for some characters) are
skipped for that font, so every truth text is honest.
"""

import html
import io
import json
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

from . import corpus, pilot, real
from .fonts import FONTS, Font
from .legacy import convert_batch
from .paths import CORPUS_DIR, IMAGES_DIR

PARA_WIDTH = 38  # code points per drawn line in a paragraph (Unicode count)
LINE_PX, PARA_PX = 44, 34
LINE_HEIGHT, PARA_HEIGHT = 2.1, 1.5  # a book's leading, not wide gaps that make tesseract invent lines
CONSONANTS = set(chr(c) for c in range(0x1000, 0x1022)) | set(chr(c) for c in range(0x1023, 0x102B))


def wrap(text: str, width: int = PARA_WIDTH) -> list[str]:
    """Greedy wrap that breaks at spaces, or at a syllable start when a word is longer than a line."""
    lines, cur = [], ""
    for word in text.split(" "):
        if len(cur) + len(word) + (1 if cur else 0) <= width:
            cur = f"{cur} {word}" if cur else word
            continue
        if cur:
            lines.append(cur)
            cur = ""
        while len(word) > width:
            cut = max(
                (i for i in range(width // 2, width + 1)
                 if i < len(word) and word[i] in CONSONANTS and word[i - 1] != "\u1039" and word[i + 1 : i + 2] not in ("\u1039", "\u103a")),
                default=width,
            )
            lines.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        lines.append(cur)
    return lines


def scanify(img: Image.Image, rng: random.Random) -> Image.Image:
    """Make a clean render look like a photocopy or camera scan of print."""
    g = img.convert("L")
    w, h = g.size
    g = g.resize((max(1, int(w * 0.62)), max(1, int(h * 0.62))), Image.LANCZOS)  # lose resolution
    g = g.filter(ImageFilter.GaussianBlur(rng.uniform(0.6, 1.1)))
    g = g.rotate(rng.uniform(-0.7, 0.7), resample=Image.BICUBIC, expand=True, fillcolor=255)
    g = ImageChops.add(g, Image.effect_noise(g.size, rng.uniform(8, 16)), 1.0, -128)  # sensor/paper noise
    g = g.point(lambda v: int(40 + v * 0.78))  # grey paper, faded ink
    buf = io.BytesIO()
    g.save(buf, "JPEG", quality=rng.randint(45, 65))
    return Image.open(io.BytesIO(buf.getvalue())).convert("L")


def _html(font: Font, rows: list[tuple[str, str, int]]) -> str:
    """rows: (element id, text with \\n for line breaks, font px)."""
    css = f'@font-face{{font-family:"f";src:url("{font.file.as_uri()}");}}'
    body = "".join(
        f'<div class="r" id="{rid}" style="font-size:{px}px;line-height:{LINE_HEIGHT if px == LINE_PX else PARA_HEIGHT}">{html.escape(text)}</div>'
        for rid, text, px in rows
    )
    return (
        f"<!doctype html><meta charset=utf-8><style>{css}"
        "body{margin:0;background:#fff}"
        ".r{display:inline-block;font-family:'f';padding:26px 34px;white-space:pre;color:#000;background:#fff}"
        f"</style><body>{body}"
    )


def _draw(font: Font, rows: list[tuple[str, str, int]], page) -> dict[str, Image.Image]:
    tmp = IMAGES_DIR.parent / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    f = tmp / f"{font.id}.html"
    f.write_text(_html(font, rows), encoding="utf-8")
    page.goto(f.as_uri())
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(150)
    out = {}
    for rid, _, _ in rows:
        png = page.locator(f"#{rid}").screenshot(animations="disabled")
        out[rid] = Image.open(io.BytesIO(png)).convert("L")
    return out


def build(fonts: list[Font] | None = None) -> Path:
    from playwright.sync_api import sync_playwright

    fonts = fonts or list(FONTS)
    items = corpus.load()
    for f in fonts:
        if not f.file.exists():
            raise SystemExit(f"font file missing: {f.file}")

    # Wrap paragraphs once (in Unicode), then convert every distinct drawn line once per legacy encoding.
    drawn: dict[str, list[str]] = {i["id"]: (wrap(i["text"]) if i["kind"] == "paragraph" else [i["text"]]) for i in items}
    unique = sorted({ln for lines in drawn.values() for ln in lines})
    converted: dict[str, dict[str, dict]] = {"unicode": {ln: {"text": ln, "notes": []} for ln in unique}}
    for kind in ("zawgyi", "win-innwa"):
        if any(f.kind == kind for f in fonts):
            converted[kind] = dict(zip(unique, convert_batch(unique, "unicode", kind), strict=True))

    manifest, skipped = [], 0
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=1, viewport={"width": 1400, "height": 900})
        for font in fonts:
            rows, meta = [], {}
            for it in items:
                notes = [n for ln in drawn[it["id"]] for n in converted[font.kind][ln]["notes"] if n["code"] == "unmapped"]
                if notes:  # this font's encoding cannot express the text exactly
                    skipped += 1
                    continue
                legacy_lines = [converted[font.kind][ln]["text"] for ln in drawn[it["id"]]]
                rid = f"r{len(rows)}"
                rows.append((rid, "\n".join(legacy_lines), LINE_PX if it["kind"] == "line" else PARA_PX))
                meta[rid] = (it, "".join(legacy_lines))
            for rid, img in _draw(font, rows, page).items():
                it, truth_legacy = meta[rid]
                for variant in ("clean", "scan"):
                    rng = random.Random(f"{it['id']}|{font.id}|{variant}")
                    out_img = img if variant == "clean" else scanify(img, rng)
                    name = f"{it['id']}__{font.id}__{variant}.{'png' if variant == 'clean' else 'jpg'}"
                    path = IMAGES_DIR / name
                    out_img.save(path, quality=90) if variant == "scan" else out_img.save(path)
                    manifest.append(
                        {
                            "image_id": name.rsplit(".", 1)[0],
                            "path": str(path.relative_to(IMAGES_DIR.parent)),
                            "item_id": it["id"],
                            "kind": it["kind"],
                            "genre": it["genre"],
                            "font": font.id,
                            "font_kind": font.kind,
                            "variant": variant,
                            "psm": 7 if it["kind"] == "line" else 6,
                            "truth_unicode": it["text"],
                            "truth_legacy": truth_legacy,
                        }
                    )
            print(f"drew {font.id}: {len(rows)} items")
        browser.close()

    manifest.extend(real.entries())  # real pages with trustworthy truth (see real.py)
    manifest.extend(pilot.entries())  # KBRL pilot lines, if scripts/kbrl_pilot.py has been run
    out = CORPUS_DIR / "manifest.jsonl"
    out.write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in manifest), encoding="utf-8")
    print(f"wrote {len(manifest)} images ({skipped} item-font pairs skipped as not exactly expressible) -> {out}")
    return out
