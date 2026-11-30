"""Consecutive-frame strip for close inspection of an animation sequence.
python -m pipeline.reference.strip <video> --start <sec> --count 24 [--every 1] --out <jpg>
Frames are decoded at native FPS (no skipping unless --every > 1); each tile is labelled with frame index + time."""
import argparse

import cv2
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("--start", type=float, required=True)
ap.add_argument("--count", type=int, default=24); ap.add_argument("--every", type=int, default=1)
ap.add_argument("--cols", type=int, default=8); ap.add_argument("--tile", type=int, default=160)
ap.add_argument("--out", required=True)
a = ap.parse_args()
cap = cv2.VideoCapture(a.video)
fps = cap.get(cv2.CAP_PROP_FPS)
start = round(a.start * fps)
cap.set(cv2.CAP_PROP_POS_FRAMES, start)
tiles, idx = [], start
while len(tiles) < a.count:
    ok, f = cap.read()
    if not ok:
        break
    if (idx - start) % a.every == 0:
        tiles.append((idx, f))
    idx += 1
tw = a.tile; th = int(tw * 16 / 9)
rows = (len(tiles) + a.cols - 1) // a.cols
sheet = Image.new("RGB", (a.cols * tw, rows * (th + 14)), "black")
d = ImageDraw.Draw(sheet)
for k, (i, f) in enumerate(tiles):
    x, y = (k % a.cols) * tw, (k // a.cols) * (th + 14)
    sheet.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)), (x, y + 14))
    d.text((x + 2, y + 1), f"f{i} {i / fps:.3f}s", fill="yellow")
sheet.save(a.out, quality=88)
print(f"{len(tiles)} frames f{tiles[0][0]}..f{tiles[-1][0]} @ {fps:.0f}fps -> {a.out}")
