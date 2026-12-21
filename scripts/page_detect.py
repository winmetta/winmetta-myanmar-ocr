"""Stage 2: PP-OCR detector on the pages (run with data/pylaia-env/bin/python, which has onnxruntime and OpenCV).

Usage: page_detect.py PAGES_DIR MODEL.onnx
Writes <id>.boxes.json (axis-aligned boxes in page pixels, reading order) and line crops in
PAGES_DIR/lines/<id>-lNN.png (original height) and PAGES_DIR/lines64/<id>-lNN.png (height 64, for PyLaia).
Post-processing follows the model's inference.yml (thresh 0.2, box_thresh 0.45, unclip 1.4) but keeps
axis-aligned boxes, which is enough for the horizontal text in these pages.
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

THRESH, BOX_THRESH, UNCLIP, MAX_SIDE = 0.2, 0.45, 1.4, 1536
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def detect(sess: ort.InferenceSession, bgr: np.ndarray) -> list[tuple[int, int, int, int]]:
    h, w = bgr.shape[:2]
    scale = min(1.0, MAX_SIDE / max(h, w))
    nh, nw = max(32, round(h * scale / 32) * 32), max(32, round(w * scale / 32) * 32)
    x = cv2.resize(bgr, (nw, nh)).astype(np.float32) / 255.0
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None]
    prob = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    mask = (prob > THRESH).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for c in contours:
        x0, y0, bw, bh = cv2.boundingRect(c)
        if min(bw, bh) < 4 or float(prob[y0 : y0 + bh, x0 : x0 + bw].mean()) < BOX_THRESH:
            continue
        d = bw * bh * UNCLIP / (2 * (bw + bh))
        x0, y0, x1, y1 = x0 - d, y0 - d, x0 + bw + d, y0 + bh + d
        boxes.append((int(max(0, x0) * w / nw), int(max(0, y0) * h / nh), int(min(nw, x1) * w / nw), int(min(nh, y1) * h / nh)))
    return sorted(boxes, key=lambda b: (b[1] + b[3]) // 2 // 20 * 10**6 + b[0])


def main() -> None:
    pages, model = Path(sys.argv[1]), sys.argv[2]
    sess = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    (pages / "lines").mkdir(exist_ok=True)
    (pages / "lines64").mkdir(exist_ok=True)
    for png in sorted(pages.glob("*.png")):
        bgr = cv2.imread(str(png))
        boxes = detect(sess, bgr)
        (pages / f"{png.stem}.boxes.json").write_text(json.dumps(boxes), encoding="utf-8")
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        for i, (x0, y0, x1, y1) in enumerate(boxes):
            crop = gray[y0:y1, x0:x1]
            if crop.size == 0:
                continue
            cv2.imwrite(str(pages / "lines" / f"{png.stem}-l{i:02d}.png"), crop)
            w64 = max(8, round(crop.shape[1] * 64 / crop.shape[0]))
            cv2.imwrite(str(pages / "lines64" / f"{png.stem}-l{i:02d}.png"), cv2.resize(crop, (w64, 64), interpolation=cv2.INTER_AREA))
        print(png.stem, len(boxes), "boxes")


if __name__ == "__main__":
    main()
