"""Local labeling tool: verify the text of real line crops, with provenance for every label.

Three steps (see the `label-*` commands):

1. `prepare`  finds lines on the scan pages with the PP-OCR detector, drafts each line with Tesseract
              best:mya and with our PyLaia model, and writes a queue ordered so the lines where the two
              engines disagree most come first (those teach the next model the most).
2. `serve`    a small web page on http://127.0.0.1:6030 (loopback only, no network, nothing leaves the
              machine). It shows a line crop and a draft; the person fixes the text and presses Enter.
3. `export`   writes the verified lines in PyLaia's format, split into train and test.

Every label records where it came from. Only text a person has looked at is `human-verified` (they accepted
a draft unchanged) or `human-corrected` (they changed it). Drafts are never labels. No text from Google
services is used (their terms restrict training on the output).

The test split is by page (frozen in data/label/splits.json), so lines of one page never sit in both train and test.
Do not train on `test`: it is the honest yardstick for comparing models.
"""

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rapidfuzz.distance import Levenshtein

from .models import all_models
from .paths import DATA, REAL_DIR, ROOT
from .report import norm
from .run import _ocr_with_retry

PORT = 6030  # winmetta-myanmar-ocr's allocation starts at 6030 (see the workspace AGENTS.md port table)
LABEL_DIR = DATA / "label"
PAGES = LABEL_DIR / "pages"
QUEUE = LABEL_DIR / "queue.jsonl"
LABELS = LABEL_DIR / "labels.jsonl"
PIDFILE = LABEL_DIR / "server.pid"
EXPORT = LABEL_DIR / "export"

PYLAIA_ENV = DATA / "pylaia-env"
PYLAIA_DIR = DATA / "pylaia"
DETECTOR = DATA / "models" / "ppocr-det" / "inference.onnx"
SCAN_PAGE = re.compile(r"^(?:pali|nissaya|prose)-.+-p\d+$")  # scan pages from real.py (not line crops, not poetry)
ALLOWED = re.compile(r"[\u1000-\u109f\u200c\s0-9A-Za-z.,;:!?'\"()\[\]\-\u2018\u2019\u201c\u201d]")


SPLITS = LABEL_DIR / "splits.json"


def assign_splits(pages: list[str]) -> dict[str, str]:
    """Page -> train/test, frozen in splits.json once made (labels must never move between splits).

    New pages are taken in hash order and go to test while fewer than a quarter of all pages are test,
    so about 25% of pages (never zero) end up in test, and lines of one page never straddle both."""
    splits = json.loads(SPLITS.read_text(encoding="utf-8")) if SPLITS.exists() else {}
    for page in sorted((p for p in pages if p not in splits), key=lambda p: hashlib.sha1(p.encode()).hexdigest()):
        n_test = sum(v == "test" for v in splits.values())
        splits[page] = "test" if n_test < max(1, round((len(splits) + 1) / 4)) else "train"
    SPLITS.write_text(json.dumps(splits, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return splits


def _checkpoint() -> Path:
    ckpts = sorted((PYLAIA_DIR / "exp1" / "experiment").glob("*lowest_va_cer.ckpt"), key=lambda p: int(re.search(r"epoch=(\d+)", p.name).group(1)))  # type: ignore[union-attr]
    if not ckpts:
        raise SystemExit(f"no PyLaia checkpoint under {PYLAIA_DIR}/exp1/experiment; train one first")
    return ckpts[-1]


def prepare() -> None:
    """Detect lines on the scan pages, draft each with Tesseract and PyLaia, write the queue."""
    pages = sorted(p for p in REAL_DIR.glob("*.png") if SCAN_PAGE.match(p.stem))
    if not pages:
        raise SystemExit(f"no scan pages in {REAL_DIR}; run import-real first")
    for tool, what in ((DETECTOR, "the PP-OCR detector (see AGENTS.md)"), (PYLAIA_ENV / "bin" / "python", "the PyLaia env at data/pylaia-env")):
        if not tool.exists():
            raise SystemExit(f"missing {tool}: needs {what}")
    PAGES.mkdir(parents=True, exist_ok=True)
    for p in pages:
        shutil.copy2(p, PAGES / p.name)
    subprocess.run([str(PYLAIA_ENV / "bin" / "python"), str(ROOT / "scripts" / "page_detect.py"), str(PAGES), str(DETECTOR)], check=True)

    ids = sorted(p.stem for p in (PAGES / "lines64").glob("*.png"))
    (PAGES / "line_ids.txt").write_text("\n".join(ids) + "\n", encoding="utf-8")
    ckpt = _checkpoint()
    decoded = subprocess.run(
        [str(PYLAIA_ENV / "bin" / "pylaia-htr-decode-ctc"), str(PYLAIA_DIR / "syms.txt"), str(PAGES / "line_ids.txt"), "--img_dirs", f"[{PAGES / 'lines64'}]",
         "--common.train_path", str(PYLAIA_DIR / "exp1"), "--common.experiment_dirname", "experiment", "--common.checkpoint", ckpt.name, "--decode.include_img_ids", "true"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    pylaia = {}
    for line in decoded.splitlines():
        parts = line.split(" ")
        pylaia[parts[0]] = "".join(parts[1:])

    best = next(m for m in all_models() if m.id == "best:mya")

    def tess(i: str) -> str:
        return _ocr_with_retry({"image_id": i, "path": f"label/pages/lines/{i}.png", "psm": 7}, best)["output"]

    with ThreadPoolExecutor(6) as pool:
        tess_out = dict(zip(ids, pool.map(tess, ids), strict=True))

    splits = assign_splits(sorted({i.rsplit("-l", 1)[0] for i in ids}))
    items = []
    for i in ids:
        page = i.rsplit("-l", 1)[0]
        t, p = tess_out[i], pylaia.get(i, "")
        a, b = norm(t), norm(p)
        disagreement = Levenshtein.normalized_distance(a, b) if (a or b) else 0.0
        items.append({"id": i, "page": page, "split": splits[page], "tesseract": t, "pylaia": p, "disagreement": round(disagreement, 3)})
    items.sort(key=lambda it: (-it["disagreement"], it["id"]))
    QUEUE.write_text("".join(json.dumps(it, ensure_ascii=False) + "\n" for it in items), encoding="utf-8")
    n_test = sum(it["split"] == "test" for it in items)
    print(f"{len(items)} lines from {len(pages)} pages; split: {len(items) - n_test} train, {n_test} test; queue: {QUEUE}")
    if not n_test:
        print("warning: no page fell in the test split; add pages before trusting any comparison")


def load_queue() -> list[dict]:
    if not QUEUE.exists():
        raise SystemExit(f"no queue at {QUEUE}; run label-prepare first")
    return [json.loads(line) for line in QUEUE.read_text(encoding="utf-8").splitlines() if line]


def load_labels() -> dict[str, dict]:
    """Latest label per id (the file is append-only, so a later entry replaces an earlier one)."""
    out: dict[str, dict] = {}
    if LABELS.exists():
        for line in LABELS.read_text(encoding="utf-8").splitlines():
            if line:
                rec = json.loads(line)
                out[rec["id"]] = rec
    return out


def clean_draft(text: str) -> str:
    """Tesseract's draft with its usual lookalikes for Myanmar marks replaced, to prefill the text box.

    Only a suggestion: the queue keeps the raw draft, and the page still shows it. A replacement can be
    wrong (a `[` or `!` may have been ၊ rather than ။), so the person still checks it against the image."""
    text = text.replace("\u1086", "\u1036")  # Shan final y -> anusvara ံ
    text = re.sub("[\u1062\u1064]", "\u104a", text)  # Sgaw Karen signs -> ၊
    text = text.replace("#", "\u104b")  # -> ။
    return re.sub(r"(?<=[\u1000-\u103f])[1!\[\]|]", "\u104b", text)


def check_text(text: str) -> list[str]:
    """Warnings for text that is probably not clean Unicode Myanmar."""
    bad = sorted({c for c in text if not ALLOWED.match(c)})
    warnings = []
    if bad:
        warnings.append("unexpected characters: " + " ".join(f"U+{ord(c):04X}" for c in bad))
    if "\u200b" in text:
        warnings.append("contains a zero-width space")
    if unicodedata.normalize("NFC", text) != text:
        warnings.append("not NFC (will be normalised on save)")
    return warnings


def save_label(item: dict, text: str, status: str) -> dict:
    text = unicodedata.normalize("NFC", text).strip()
    rec = {"id": item["id"], "page": item["page"], "split": item["split"], "status": status, "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    if status == "labeled":
        if not text:
            raise ValueError("empty text; use discard for a line that is not text")
        drafts = {"tesseract": item["tesseract"], "tesseract-cleaned": clean_draft(item["tesseract"]), "pylaia": item["pylaia"]}
        same = [name for name, draft in drafts.items() if norm(draft) == norm(text)]
        rec.update(text=text, label_source="human-verified" if same else "human-corrected", matched_draft=same)
    else:
        rec.update(text="", label_source="discarded")
    with LABELS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def export() -> None:
    """Write verified lines in PyLaia's format under data/label/export/ (train.txt, test.txt, tsv with provenance)."""
    queue = {it["id"]: it for it in load_queue()}
    labels = {i: r for i, r in load_labels().items() if r["status"] == "labeled" and i in queue}
    syms = {}
    for line in (PYLAIA_DIR / "syms.txt").read_text(encoding="utf-8").splitlines():
        s, n = line.rsplit(" ", 1)
        syms[s] = int(n)
    if EXPORT.exists():
        shutil.rmtree(EXPORT)
    (EXPORT / "img").mkdir(parents=True)
    rows = {"train": [], "test": []}
    unknown: dict[str, int] = {}
    for i, rec in sorted(labels.items()):
        text = "".join(rec["text"].split())  # PyLaia training here uses text without spaces, like the synthetic lines
        bad = [c for c in text if c not in syms]
        for c in bad:
            unknown[c] = unknown.get(c, 0) + 1
        if bad:
            continue
        shutil.copy2(PAGES / "lines64" / f"{i}.png", EXPORT / "img" / f"{i}.png")
        rows[rec["split"]].append((i, text, rec["label_source"]))
    for split, lst in rows.items():
        (EXPORT / f"{split}.txt").write_text("".join(f"{i} {' '.join(text)}\n" for i, text, _ in lst), encoding="utf-8")
        (EXPORT / f"{split}.tsv").write_text("".join(f"{i}\t{src}\t{text}\n" for i, text, src in lst), encoding="utf-8")
    shutil.copy2(PYLAIA_DIR / "syms.txt", EXPORT / "syms.txt")
    print(f"exported {len(rows['train'])} train and {len(rows['test'])} test lines to {EXPORT}")
    if unknown:
        print("skipped lines with characters missing from syms.txt:", ", ".join(f"U+{ord(c):04X} x{n}" for c, n in sorted(unknown.items())))
        print("(a new symbol changes the output size, so fine-tuning the current checkpoint needs a model with extended symbols)")


# ---------------------------------------------------------------- server

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Win Metta line labeling</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root { color-scheme: light dark; font-family: system-ui, sans-serif; }
body { max-width: 60rem; margin: 1.5rem auto; padding: 0 1rem; }
header { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: .5rem; }
.crop { background: #fff; border: 1px solid #8886; padding: .5rem; overflow-x: scroll; margin: 1rem 0; }
/* macOS hides scrollbars until you scroll; styling them keeps this one on screen (Chrome, Safari, Edge) */
.crop::-webkit-scrollbar { -webkit-appearance: none; height: 14px; }
.crop::-webkit-scrollbar-track { background: #ddd; border-radius: 7px; }
.crop::-webkit-scrollbar-thumb { background: #777; border-radius: 7px; border: 2px solid #ddd; }
.crop img { display: block; height: 7rem; max-width: none; }
textarea { width: 100%; box-sizing: border-box; font: 1.7rem/1.9 "Noto Sans Myanmar", "Myanmar Sangam MN", "Myanmar MN", "Padauk", sans-serif; padding: .4rem; }
.draft { display: flex; gap: .5rem; align-items: center; margin: .25rem 0; }
.draft b { width: 6rem; flex: none; }
.draft span { font: 1.3rem/1.7 "Noto Sans Myanmar", "Myanmar Sangam MN", "Myanmar MN", sans-serif; flex: 1; overflow-wrap: anywhere; }
button { font: inherit; padding: .35rem .8rem; cursor: pointer; }
.row { display: flex; gap: .5rem; flex-wrap: wrap; margin: .75rem 0; }
.warn { color: #b45309; min-height: 1.4rem; }
.meta { opacity: .7; font-size: .9rem; }
</style></head><body>
<header><h1 style="font-size:1.2rem;margin:0">Line labeling</h1><div id="stats" class="meta"></div></header>
<p class="meta">Fix the text so it matches the image exactly, in Unicode. Enter saves. Drafts are guesses, not truth. Nothing leaves this computer.</p>
<div class="meta" id="where"></div>
<div class="crop"><img id="img" alt="line crop"></div>
<div class="draft"><b>Tesseract</b><span id="d1" lang="my"></span><button id="u1">Use</button></div>
<div class="draft"><b>PyLaia</b><span id="d2" lang="my"></span><button id="u2">Use</button></div>
<textarea id="text" rows="2" lang="my" spellcheck="false" autofocus></textarea>
<div class="warn" id="warn"></div>
<div class="row">
  <button id="prev">Back</button>
  <button id="save"><b>Save &amp; next</b> (Enter)</button>
  <button id="discard">Not a text line</button>
  <button id="skip">Skip</button>
  <label><input type="checkbox" id="all"> show already labeled</label>
</div>
<script>
let items = [], labels = {}, order = [], pos = 0, seen = null;  // seen: line ids already left, for Back
const $ = id => document.getElementById(id);
const todo = () => items.filter(it => $('all').checked || !labels[it.id]);
async function load(keepId) {
  const d = await (await fetch('/api/state')).json();
  items = d.items; labels = d.labels;
  // after a reload, Back still reaches earlier labels, newest first
  seen ??= Object.values(labels).sort((a, b) => a.time.localeCompare(b.time)).map(l => l.id).filter(id => items.some(it => it.id === id));
  order = todo();
  pos = keepId ? Math.max(0, order.findIndex(it => it.id === keepId)) : 0;
  show();
}
function stats() {
  const done = Object.values(labels).filter(l => l.status === 'labeled');
  const t = done.filter(l => l.split === 'test').length;
  $('stats').textContent = `${done.length} labeled of ${items.length} (${t} test) · ${order.length} in view`;
}
function show() {
  stats();
  const it = order[pos];
  if (!it) { $('where').textContent = 'Nothing left in this view.'; $('img').removeAttribute('src'); $('text').value = ''; return; }
  // position in the whole queue, so it stays the same however many lines are hidden
  $('where').textContent = `${items.findIndex(x => x.id === it.id) + 1} of ${items.length} · ${it.page} · ${it.id.split('-l').pop()} · ${it.split} · engines differ ${Math.round(it.disagreement * 100)}%` + (labels[it.id] ? (labels[it.id].status === 'discarded' ? ' · marked not a text line' : ` · already ${labels[it.id].status}`) : '');
  $('img').src = '/img/' + it.id + '.png';
  $('img').parentElement.scrollLeft = 0;  // every line starts at its left end
  $('d1').textContent = it.tesseract || '(empty)';
  $('d2').textContent = it.pylaia || '(empty)';
  // a saved line shows what was saved, so a discarded one stays empty instead of showing a draft again
  $('text').value = labels[it.id] ? labels[it.id].text : it.prefill || it.pylaia || '';
  check(); $('text').focus();
}
function check() {
  const t = $('text').value;
  const bad = [...new Set([...t].filter(c => !/[\\u1000-\\u109f\\u200c\\s0-9A-Za-z.,;:!?'"()\\[\\]\\-\\u2018\\u2019\\u201c\\u201d]/.test(c)))];
  $('warn').textContent = bad.length ? 'Unexpected characters: ' + bad.map(c => 'U+' + c.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')).join(' ') : (t.includes('\\u200b') ? 'Contains a zero-width space' : '');
}
async function send(status) {
  const it = order[pos]; if (!it) return;
  const r = await fetch('/api/label', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: it.id, text: $('text').value, status }) });
  if (!r.ok) { $('warn').textContent = (await r.json()).error; return; }
  const rec = await r.json(); labels[it.id] = rec; seen.push(it.id);
  if (!$('all').checked) { order.splice(pos, 1); if (pos >= order.length) pos = 0; } else pos = Math.min(pos + 1, order.length - 1);
  show();
}
$('save').onclick = () => send('labeled');
$('discard').onclick = () => send('discarded');
$('skip').onclick = () => { if (order[pos]) seen.push(order[pos].id); pos = (pos + 1) % Math.max(order.length, 1); show(); };
function back() {
  let id = seen.pop();
  while (id && id === order[pos]?.id) id = seen.pop();
  if (!id) { $('warn').textContent = 'No earlier line.'; return; }
  let i = order.findIndex(it => it.id === id);
  if (i < 0) { order.splice(pos, 0, items.find(it => it.id === id)); i = pos; }  // a saved line has left the view: put it back
  pos = i; show();
}
$('prev').onclick = back;
$('u1').onclick = () => { $('text').value = order[pos].tesseract; check(); $('text').focus(); };
$('u2').onclick = () => { $('text').value = order[pos].pylaia; check(); $('text').focus(); };
$('all').onchange = () => load(order[pos]?.id);
$('text').oninput = check;
$('text').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send('labeled'); } };
load();
</script></body></html>
"""


def make_handler(queue: list[dict]):
    by_id = {it["id"]: it for it in queue}
    shown = [{**it, "prefill": clean_draft(it["tesseract"])} for it in queue]
    allowed_hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "label"

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: object) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            if self.headers.get("Host") not in allowed_hosts:  # blocks DNS rebinding
                self._json(403, {"error": "bad Host header"})
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802
            if not self._host_ok():
                return
            if self.path == "/":
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                self._json(200, {"items": shown, "labels": load_labels()})
            elif (m := re.fullmatch(r"/img/([A-Za-z0-9._-]+)\.png", self.path)) and m.group(1) in by_id:
                self._send(200, (PAGES / "lines" / f"{m.group(1)}.png").read_bytes(), "image/png")
            else:
                self._json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._host_ok():
                return
            if self.path != "/api/label" or not (self.headers.get("Content-Type") or "").startswith("application/json"):
                self._json(400, {"error": "bad request"})
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                item = by_id[body["id"]]
                if body["status"] not in ("labeled", "discarded"):
                    raise ValueError("bad status")
                self._json(200, save_label(item, str(body.get("text", "")), body["status"]))
            except (KeyError, ValueError, json.JSONDecodeError) as e:
                self._json(400, {"error": f"{type(e).__name__}: {e}"})

        def log_message(self, fmt: str, *args: object) -> None:
            pass

    return Handler


def serve() -> None:
    queue = load_queue()
    LABEL_DIR.mkdir(parents=True, exist_ok=True)
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(queue))
    except OSError as e:
        raise SystemExit(f"port {PORT} is busy ({e}); stop what is using it (label-stop stops only a server this tool started)") from e
    PIDFILE.write_text(str(os.getpid()), encoding="utf-8")
    print(f"labeling {len(queue)} lines at http://127.0.0.1:{PORT}/  (Ctrl-C or `just label-stop` to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        PIDFILE.unlink(missing_ok=True)


def stop() -> None:
    """Stop the server this tool started (by pidfile), and nothing else."""
    if not PIDFILE.exists():
        print("no labeling server recorded")
        return
    pid = int(PIDFILE.read_text(encoding="utf-8"))
    cmd = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
    if "winmetta" in cmd and "label-serve" in cmd:
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        print(f"stopped labeling server {pid}")
    else:
        print(f"pid {pid} is not our server any more; not touching it")
    PIDFILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit("use `winmetta-myanmar-ocr label-prepare|label-serve|label-stop|label-export`")
