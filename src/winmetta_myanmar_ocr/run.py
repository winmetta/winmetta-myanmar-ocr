"""Run every model on every benchmark image with the tesseract command line. Results are appended to
data/results/ocr.jsonl as they finish, and (image, model) pairs already there are skipped, so an
interrupted run resumes."""

import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .models import Model, all_models
from .paths import CORPUS_DIR, DATA, RESULTS_DIR, TESSERACT

OUT = RESULTS_DIR / "ocr.jsonl"


def load_manifest() -> list[dict]:
    path = CORPUS_DIR / "manifest.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_results() -> list[dict]:
    if not OUT.exists():
        return []
    return [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]


def _ocr(entry: dict, model: Model) -> dict:
    cmd = [TESSERACT, str(DATA / entry["path"]), "stdout", "--tessdata-dir", str(model.tessdata_dir), "-l", model.lang, "--psm", str(entry["psm"])]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "OMP_THREAD_LIMIT": "1"}, check=False, timeout=300)
    return {
        "image_id": entry["image_id"],
        "model": model.id,
        "output": proc.stdout.strip(),
        "secs": round(time.monotonic() - t0, 3),
        "ok": proc.returncode == 0,
    }


def run(workers: int | None = None, limit: int | None = None, models: list[str] | None = None) -> None:
    manifest = load_manifest()
    if limit:
        manifest = manifest[:limit]
    chosen = [m for m in all_models() if not models or m.id in models]
    for m in chosen:
        if not m.file.exists():
            raise SystemExit(f"missing {m.file}; run `fetch` first")
    done = {(r["image_id"], r["model"]) for r in load_results()}
    jobs = [(e, m) for e in manifest for m in chosen if (e["image_id"], m.id) not in done]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    workers = workers or max(2, (os.cpu_count() or 4) - 2)
    print(f"{len(jobs)} tesseract runs ({len(done)} already done) with {workers} workers")
    t0, n = time.monotonic(), 0
    with OUT.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(workers) as pool:
        for fut in as_completed([pool.submit(_ocr, e, m) for e, m in jobs]):
            fh.write(json.dumps(fut.result(), ensure_ascii=False) + "\n")
            fh.flush()
            n += 1
            if n % 200 == 0:
                rate = n / (time.monotonic() - t0)
                print(f"  {n}/{len(jobs)}  {rate:.1f} runs/s  eta {(len(jobs) - n) / rate / 60:.1f} min")
    print(f"done in {(time.monotonic() - t0) / 60:.1f} min")
