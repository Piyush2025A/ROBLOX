"""Procedural, original textures and face-expression atlases for character assets.

Everything is generated from code (seeded) so assets are reproducible and contain no third-party art.
Output: assets/textures/*.png (power-of-two sizes, sRGB).

python -m pipeline.assets.textures
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "textures"
RNG = np.random.default_rng(1234)


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / name, optimize=True)
    return name


def noise(size, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((size // scale + 2, size // scale + 2))
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    return np.asarray(img).astype(np.float32) / 255.0


def fabric_base(size, rgb, grain=0.06, seed=0):
    n = noise(size, 4, seed) * 0.6 + noise(size, 32, seed + 1) * 0.4
    a = np.array(rgb, np.float32)[None, None, :] / 255.0
    img = a * (1 - grain + 2 * grain * n[..., None])
    return img


def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def knit(rgb, size=512, rows=24, seed=0):
    """Stockinette knit: rows of V stitches with per-stitch shading."""
    base = fabric_base(size, rgb, 0.04, seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cell = size / rows
    u = (x % cell) / cell
    v = (y % cell) / cell
    # V stitch: two slanted lobes
    lobe = np.minimum(np.abs(u - 0.5 + (v - 0.5) * 0.5), np.abs(u - 0.5 - (v - 0.5) * 0.5))
    shade = 0.82 + 0.28 * np.clip(1 - lobe * 3.2, 0, 1) - 0.12 * (v > 0.9)
    return to_img(base * shade[..., None])


def cable_knit(rgb, size=512, seed=0):
    img = np.asarray(knit(rgb, size, 32, seed)).astype(np.float32) / 255
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    period = size / 4
    for c in range(4):
        cx = (c + 0.5) * period
        twist = np.sin(y / size * 2 * math.pi * 4) * period * 0.12
        d = np.abs(x - cx - twist)
        rope = np.clip(1 - d / (period * 0.18), 0, 1)
        img *= (1 + 0.18 * rope - 0.15 * (np.abs(d - period * 0.22) < 3))[..., None]
    return to_img(img)


def plaid(c1, c2, c3, size=512, seed=0):
    base = fabric_base(size, c1, 0.05, seed)
    y, x = np.mgrid[0:size, 0:size]
    p = size // 4
    band = lambda t, w: (t % p) < w
    a = np.array(c2, np.float32) / 255
    b = np.array(c3, np.float32) / 255
    m1 = band(x, p // 3) | band(y, p // 3)
    m2 = band(x + p // 2, 6) | band(y + p // 2, 6)
    both = band(x, p // 3) & band(y, p // 3)
    out = base.copy()
    out[m1] = out[m1] * 0.45 + a * 0.55
    out[both] = a * 0.8
    out[m2] = b
    twill = ((x + y) % 4 < 2) * 0.05
    return to_img(out * (1 - twill[..., None]))


def denim(rgb, size=512, seed=0):
    base = fabric_base(size, rgb, 0.08, seed)
    y, x = np.mgrid[0:size, 0:size]
    twill = 0.9 + 0.1 * (((x + y) // 2) % 3 == 0)
    return to_img(base * twill[..., None])


def wool(rgb, size=512, seed=0):
    base = fabric_base(size, rgb, 0.07, seed)
    n = noise(size, 2, seed + 9)
    return to_img(base * (0.94 + 0.08 * n[..., None]))


def leather(rgb, size=512, seed=0):
    base = fabric_base(size, rgb, 0.12, seed)
    n = noise(size, 8, seed + 3)
    crack = (np.abs(n - 0.5) < 0.012) * 0.25
    return to_img(base * (1 - crack[..., None]))


def hair(rgb, size=512, seed=0):
    r = np.random.default_rng(seed)
    base = fabric_base(size, rgb, 0.04, seed)
    img = to_img(base)
    d = ImageDraw.Draw(img)
    lo = tuple(int(c * 0.7) for c in rgb)
    hi = tuple(min(255, int(c * 1.25 + 10)) for c in rgb)
    for _ in range(700):
        x = r.integers(0, size)
        y0 = r.integers(-40, size)
        L = r.integers(40, 140)
        col = lo if r.random() < 0.6 else hi
        d.line([(x, y0), (x + r.integers(-6, 7), y0 + L)], fill=col, width=int(r.integers(1, 3)))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def hair_smooth(rgb, size=512, seed=0):
    """Soft, glossy sculpted-hair texture: fine flowing strands, low contrast (shape carries the style)."""
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    wave = np.sin(x / size * 2 * math.pi * 6 + np.sin(y / size * 2 * math.pi * 2) * 1.5)
    strands = 0.5 + 0.5 * np.sin(x * 0.9 + wave * 6 + r.random() * 6)
    fine = noise(size, 2, seed) * 0.5 + 0.5
    v = 0.9 + 0.07 * strands + 0.05 * (fine - 0.5)
    base = np.array(rgb, np.float32)[None, None, :] / 255.0
    return to_img(base * v[..., None])


def fur(size=512, seed=0):
    """Near-white strand detail; multiplied with the vertex colours that hold breed patterns."""
    r = np.random.default_rng(seed)
    img = Image.new("RGB", (size, size), (236, 236, 236))
    d = ImageDraw.Draw(img)
    for _ in range(2600):
        x, y = r.integers(0, size, 2)
        L = r.integers(6, 18)
        g = int(r.integers(196, 255))
        d.line([(x, y), (x + r.integers(-3, 4), y + L)], fill=(g, g, g), width=1)
    return img.filter(ImageFilter.GaussianBlur(0.5))


def stars_blanket(rgb, size=512, seed=0):
    img = to_img(fabric_base(size, rgb, 0.05, seed))
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(seed)
    for i in range(36):
        cx, cy = (i % 6 + 0.5) * size / 6 + r.integers(-8, 8), (i // 6 + 0.5) * size / 6 + r.integers(-8, 8)
        pts = []
        for k in range(10):
            ang = math.pi / 2 + k * math.pi / 5
            rad = 12 if k % 2 == 0 else 5
            pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
        d.polygon(pts, fill=(255, 250, 225))
    return img


def frosted_globe(size=512):
    """Porch-light globe: hot centre, frosted falloff, faint ribs."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    r = np.hypot(x - 0.5, y - 0.45)
    core = np.clip(1.15 - r * 1.6, 0, 1) ** 1.5
    ribs = 0.96 + 0.04 * np.cos(x * 2 * math.pi * 12)
    warm = np.stack([np.ones_like(core), 0.93 * np.ones_like(core), 0.78 * np.ones_like(core)], -1)
    v = (0.55 + 0.45 * core)[..., None] * warm * ribs[..., None]
    return to_img(v)


# ---------------------------------------------------------------- face atlases (4x4, 1024 px, RGBA)

HUMAN_EXPR = ["neutral", "smile", "grin", "laugh", "shock", "scared", "worried", "sad",
              "cry", "angry", "sleep", "trance", "determined", "wink", "talk", "sob"]
DOG_EXPR = ["neutral", "happy", "alert", "angry", "scared", "sleep", "sad", "blink",
            "wide", "tired", "love", "focused", "neutral_l", "neutral_r", "cloudy", "puppy"]


def _eye(d, cx, cy, rx, ry, pupil=True, hl=True, col=(20, 18, 24), shift=(0, 0)):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    if hl:
        d.ellipse([cx - rx * 0.55 + shift[0], cy - ry * 0.65 + shift[1], cx - rx * 0.05 + shift[0], cy - ry * 0.15 + shift[1]],
                  fill=(255, 255, 255))


def _closed(d, cx, cy, w, up=True, width=10, col=(20, 18, 24)):
    box = [cx - w, cy - w * 0.6, cx + w, cy + w * 0.6]
    d.arc(box, 200, 340, fill=col, width=width) if up else d.arc(box, 20, 160, fill=col, width=width)


def _brow(d, x0, y0, x1, y1, width=10, col=(40, 30, 28)):
    d.line([(x0, y0), (x1, y1)], fill=col, width=width)
    for p in [(x0, y0), (x1, y1)]:
        d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=col)


def _tear(d, x, y, s=1.0):
    d.ellipse([x - 9 * s, y, x + 9 * s, y + 18 * s], fill=(90, 170, 245))
    d.polygon([(x - 8 * s, y + 6 * s), (x + 8 * s, y + 6 * s), (x, y - 10 * s)], fill=(90, 170, 245))
    d.ellipse([x - 4 * s, y + 4 * s, x, y + 8 * s], fill=(220, 240, 255))


def human_face(name, S=256):
    """Original 2D decal face (eyes, brows, mouth) on transparent background, 256x256."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink, mouth_red = (24, 20, 26), (120, 40, 40)
    L, R, ey = 88, 168, 112
    if name in ("neutral", "talk", "smile", "grin", "determined", "worried", "sad"):
        _eye(d, L, ey, 13, 18); _eye(d, R, ey, 13, 18)
    if name == "neutral":
        d.line([(112, 172), (144, 172)], fill=ink, width=8)
    if name == "talk":
        d.ellipse([114, 160, 142, 186], fill=mouth_red, outline=ink, width=6)
    if name == "smile":
        d.arc([100, 140, 156, 186], 20, 160, fill=ink, width=8)
    if name == "grin":
        d.chord([96, 140, 160, 196], 0, 180, fill=(255, 255, 255), outline=ink, width=7)
        d.line([(100, 168), (156, 168)], fill=ink, width=4)
    if name == "laugh":
        _closed(d, L, ey, 16); _closed(d, R, ey, 16)
        img2 = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(img); d2 = d
        d.chord([94, 138, 162, 206], 0, 180, fill=mouth_red, outline=ink, width=7)
        d.chord([104, 176, 152, 204], 180, 360, fill=(230, 110, 120))
    if name in ("shock", "scared", "trance"):
        if name == "trance":
            for cx in (L, R):
                d.ellipse([cx - 16, ey - 20, cx + 16, ey + 20], fill=(250, 252, 255), outline=(180, 200, 215), width=4)
            d.line([(116, 174), (140, 174)], fill=ink, width=6)
        else:
            for cx in (L, R):
                d.ellipse([cx - 18, ey - 22, cx + 18, ey + 22], fill=(255, 255, 255), outline=ink, width=6)
                _eye(d, cx, ey + 2, 7, 9, hl=False)
            d.ellipse([110, 150, 146, 198], fill=mouth_red, outline=ink, width=7)
            _brow(d, L - 22, 70, L + 16, 62); _brow(d, R - 16, 62, R + 22, 70)
            if name == "scared":
                d.polygon([(200, 70), (212, 98), (188, 98)], fill=(150, 210, 250))
                d.ellipse([188, 88, 212, 112], fill=(150, 210, 250))
    if name == "worried":
        _brow(d, L - 20, 82, L + 16, 72); _brow(d, R - 16, 72, R + 20, 82)
        d.arc([104, 168, 152, 200], 200, 340, fill=ink, width=7)
    if name == "sad":
        _brow(d, L - 18, 84, L + 16, 76); _brow(d, R - 16, 76, R + 18, 84)
        d.arc([106, 170, 150, 202], 200, 340, fill=ink, width=7)
    if name in ("cry", "sob"):
        _closed(d, L, ey + 6, 16, up=False); _closed(d, R, ey + 6, 16, up=False)
        _brow(d, L - 18, 80, L + 16, 72); _brow(d, R - 16, 72, R + 18, 80)
        for i in range(1 if name == "cry" else 3):
            _tear(d, L - 2, ey + 22 + i * 26); _tear(d, R + 2, ey + 22 + i * 26)
        if name == "cry":
            d.arc([106, 170, 150, 200], 200, 340, fill=ink, width=7)
        else:
            d.chord([102, 158, 154, 204], 180, 360, fill=mouth_red, outline=ink, width=6)
    if name == "angry":
        _eye(d, L, ey + 4, 12, 13); _eye(d, R, ey + 4, 12, 13)
        _brow(d, L - 22, 80, L + 18, 96, 11); _brow(d, R - 18, 96, R + 22, 80, 11)
        d.rectangle([108, 166, 148, 186], fill=(255, 255, 255), outline=ink, width=6)
        d.line([(108, 176), (148, 176)], fill=ink, width=3)
    if name == "sleep":
        _closed(d, L, ey + 4, 15, up=False, width=8); _closed(d, R, ey + 4, 15, up=False, width=8)
        d.arc([116, 166, 140, 186], 20, 160, fill=ink, width=6)
    if name == "determined":
        _brow(d, L - 22, 82, L + 18, 90, 11); _brow(d, R - 18, 90, R + 22, 82, 11)
        d.line([(108, 174), (148, 170)], fill=ink, width=8)
    if name == "wink":
        _eye(d, L, ey, 13, 18); _closed(d, R, ey, 15)
        d.arc([100, 140, 156, 186], 20, 160, fill=ink, width=8)
    return img


def dog_face(name, S=256):
    """Dog eyes + brows decal (muzzle, nose and jaw are geometry)."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    L, R, ey = 76, 180, 138
    brow = (60, 40, 30)
    if name in ("neutral", "alert", "happy", "puppy", "focused", "neutral_l", "neutral_r", "wide", "love", "cloudy", "tired", "sad"):
        rx, ry = (17, 21) if name != "puppy" else (21, 25)
        sh = {"neutral_l": (-6, 0), "neutral_r": (6, 0)}.get(name, (0, 0))
        for cx in (L, R):
            _eye(d, cx + sh[0], ey, rx, ry, col=(30, 20, 14))
        if name == "cloudy":
            for cx in (L, R):
                d.ellipse([cx - 12, ey - 6, cx + 14, ey + 18], fill=(190, 200, 210, 170))
            d.ellipse([L - 26, ey + 26, L - 18, ey + 34], fill=(170, 170, 170, 255))  # grey fleck under left eye
        if name == "happy":
            img = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
            _closed(d, L, ey, 18, width=10, col=(30, 20, 14)); _closed(d, R, ey, 18, width=10, col=(30, 20, 14))
        if name == "alert":
            _brow(d, L - 16, ey - 42, L + 14, ey - 46, 9, brow); _brow(d, R - 14, ey - 46, R + 16, ey - 42, 9, brow)
        if name == "focused":
            _brow(d, L - 18, ey - 34, L + 16, ey - 28, 9, brow); _brow(d, R - 16, ey - 28, R + 18, ey - 34, 9, brow)
        if name in ("sad", "tired"):
            _brow(d, L - 16, ey - 30, L + 16, ey - 38, 9, brow); _brow(d, R - 16, ey - 38, R + 16, ey - 30, 9, brow)
            if name == "tired":
                for cx in (L, R):
                    d.rectangle([cx - 20, ey - 24, cx + 20, ey - 4], fill=(0, 0, 0, 0))
                    d.line([(cx - 18, ey - 4), (cx + 18, ey - 4)], fill=(30, 20, 14), width=7)
        if name == "love":
            for cx in (L, R):
                d.rectangle([cx - 22, ey - 26, cx + 22, ey + 26], fill=(0, 0, 0, 0))
                d.ellipse([cx - 18, ey - 16, cx, ey + 2], fill=(235, 60, 90)); d.ellipse([cx, ey - 16, cx + 18, ey + 2], fill=(235, 60, 90))
                d.polygon([(cx - 18, ey - 6), (cx + 18, ey - 6), (cx, ey + 18)], fill=(235, 60, 90))
        if name == "wide":
            for cx in (L, R):
                d.ellipse([cx - 22, ey - 26, cx + 22, ey + 26], fill=(255, 255, 255), outline=(30, 20, 14), width=5)
                _eye(d, cx, ey, 9, 11, hl=False, col=(30, 20, 14))
    if name == "angry":
        for cx in (L, R):
            _eye(d, cx, ey + 4, 15, 15, col=(30, 20, 14))
        _brow(d, L - 22, ey - 34, L + 18, ey - 16, 11, brow); _brow(d, R - 18, ey - 16, R + 22, ey - 34, 11, brow)
    if name == "scared":
        for cx in (L, R):
            d.ellipse([cx - 20, ey - 24, cx + 20, ey + 24], fill=(255, 255, 255), outline=(30, 20, 14), width=5)
            _eye(d, cx, ey + 4, 8, 10, hl=False, col=(30, 20, 14))
        _brow(d, L - 18, ey - 34, L + 16, ey - 44, 9, brow); _brow(d, R - 16, ey - 44, R + 18, ey - 34, 9, brow)
    if name in ("sleep", "blink"):
        _closed(d, L, ey + 4, 18, up=False, width=9, col=(30, 20, 14)); _closed(d, R, ey + 4, 18, up=False, width=9, col=(30, 20, 14))
    return img


def atlas(names, fn, out):
    A = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for i, n in enumerate(names):
        A.paste(fn(n), ((i % 4) * 256, (i // 4) * 256))
    return save(A, out)


def main():
    made = [
        save(cable_knit((236, 228, 210), seed=1), "knit_cream.png"),
        save(knit((218, 170, 60), seed=2), "knit_mustard.png"),
        save(plaid((70, 105, 160), (30, 50, 95), (235, 235, 230), seed=3), "plaid_blue.png"),
        save(denim((60, 80, 120), seed=4), "denim_dark.png"),
        save(denim((176, 150, 110), seed=5), "chino_khaki.png"),
        save(wool((126, 130, 136), seed=6), "wool_grey.png"),
        save(wool((40, 46, 66), seed=7), "wool_navy.png"),
        save(leather((112, 72, 44), seed=8), "leather_brown.png"),
        save(leather((28, 26, 26), seed=9), "leather_black.png"),
        save(fur(seed=12), "fur_detail.png"),
        save(stars_blanket((176, 226, 208), seed=13), "blanket_mint.png"),
        save(wool((250, 205, 180), seed=14), "knit_peach.png"),
        save(wool((236, 236, 232), seed=15), "cotton_white.png"),
        save(frosted_globe(), "globe_frosted.png"),
        save(hair_smooth((86, 54, 34), seed=20), "hair_smooth_brown.png"),
        save(hair_smooth((150, 62, 36), seed=21), "hair_smooth_auburn.png"),
    ]
    from pipeline.assets import faces
    for st in faces.HUMAN_STYLES:
        made.append(save(faces.atlas(HUMAN_EXPR, faces.human_face, faces.HUMAN_STYLES[st]), f"face_human_{st}_atlas.png"))
    for st in faces.DOG_STYLES:
        made.append(save(faces.atlas(DOG_EXPR, faces.dog_face, faces.DOG_STYLES[st]), f"face_{st}_atlas.png"))
    (OUT / "atlas_index.json").write_text(__import__("json").dumps({"human": HUMAN_EXPR, "dog": DOG_EXPR, "grid": 4}, indent=1))
    print(f"{len(made)} textures -> {OUT}")


if __name__ == "__main__":
    main()
