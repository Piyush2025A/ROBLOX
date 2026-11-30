"""Procedural environment textures (seeded, original). Output: assets/textures/env_*.png (512 px, tileable-ish).

python -m pipeline.assets.env_textures
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pipeline.assets.textures import OUT, fabric_base, noise, save, to_img


def clapboard(rgb, size=512, boards=8, seed=0):
    """Horizontal lap siding: each board darker at its lower lip, subtle grain."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    h = size / boards
    v = (y % h) / h
    shade = 0.82 + 0.2 * v - 0.25 * (v > 0.93)
    grain = 0.97 + 0.03 * np.sin(x * 0.08 + noise(size, 16, seed) * 9)
    base = fabric_base(size, rgb, 0.04, seed)
    return to_img(base * (shade * grain)[..., None])


def shingles(rgb, size=512, rows=10, seed=0):
    r = np.random.default_rng(seed)
    img = to_img(fabric_base(size, rgb, 0.06, seed))
    d = ImageDraw.Draw(img)
    h = size // rows
    for row in range(rows):
        off = (row % 2) * (h // 2)
        for c in range(-1, size // h + 1):
            k = float(r.uniform(0.75, 1.1))
            col = tuple(int(v * k) for v in rgb)
            x0 = c * h + off
            d.rectangle([x0 + 1, row * h + 1, x0 + h - 1, row * h + h - 1], fill=col)
            d.line([(x0, row * h + h - 1), (x0 + h, row * h + h - 1)], fill=tuple(int(v * 0.55) for v in rgb), width=3)
    return img


def asphalt(size=512, seed=0):
    n = noise(size, 2, seed) * 0.6 + noise(size, 12, seed + 1) * 0.4
    v = 0.26 + 0.1 * n
    r = np.random.default_rng(seed)
    speck = (r.random((size, size)) > 0.985) * 0.12
    base = np.stack([v + speck, v + speck, v * 1.04 + speck], -1)
    return to_img(base)


def concrete(size=512, seed=0, slabs=2):
    n = noise(size, 4, seed) * 0.5 + noise(size, 32, seed + 1) * 0.5
    v = 0.7 + 0.08 * n
    img = to_img(np.stack([v, v * 0.98, v * 0.95], -1))
    d = ImageDraw.Draw(img)
    for i in range(slabs + 1):
        p = int(i * size / slabs)
        d.line([(0, p), (size, p)], fill=(120, 118, 112), width=3)
    return img


def grass(size=512, seed=0):
    r = np.random.default_rng(seed)
    base = fabric_base(size, (78, 128, 52), 0.12, seed)
    img = to_img(base)
    d = ImageDraw.Draw(img)
    for _ in range(5000):
        x, y = r.integers(0, size, 2)
        g = int(r.integers(90, 160))
        d.line([(x, y), (x + r.integers(-2, 3), y - r.integers(3, 8))], fill=(int(g * 0.55), g, int(g * 0.35)), width=1)
    return img.filter(ImageFilter.GaussianBlur(0.4))


def bark(size=512, seed=0):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    n = noise(size, 8, seed)
    v = 0.75 + 0.25 * np.sin(x * 0.12 + n * 10)
    return to_img(np.stack([0.36 * v, 0.25 * v, 0.17 * v], -1))


def leaves(rgb, size=512, seed=0):
    r = np.random.default_rng(seed)
    img = to_img(fabric_base(size, rgb, 0.1, seed))
    d = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = r.integers(0, size, 2)
        k = float(r.uniform(0.7, 1.25))
        rr = int(r.integers(5, 11))
        d.ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=tuple(min(255, int(v * k)) for v in rgb))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def wood_floor(rgb, size=512, planks=6, seed=0):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    w = size / planks
    idx = (x // w).astype(int)
    tone = r.uniform(0.85, 1.1, planks + 1)[idx]
    grain = 0.93 + 0.07 * np.sin(y * 0.05 + noise(size, 8, seed) * 12 + idx * 3)
    seam = 1 - 0.35 * ((x % w) < 2.5)
    base = np.array(rgb, np.float32) / 255
    return to_img(base[None, None, :] * (tone * grain * seam)[..., None])


def wallpaper(c1, c2, size=512, seed=0):
    img = to_img(fabric_base(size, c1, 0.03, seed))
    d = ImageDraw.Draw(img)
    for i in range(0, size, 64):
        d.rectangle([i, 0, i + 18, size], fill=c2)
    for yy in range(16, size, 64):
        for xx in range(40, size, 64):
            d.ellipse([xx - 5, yy - 5, xx + 5, yy + 5], fill=c2)
    return img


def stripes(c1, c2, size=512, n=8):
    img = Image.new("RGB", (size, size), c1)
    d = ImageDraw.Draw(img)
    w = size // n
    for i in range(0, n, 2):
        d.rectangle([i * w, 0, i * w + w - 1, size], fill=c2)
    return to_img(np.asarray(img).astype(np.float32) / 255 * (0.95 + 0.05 * noise(size, 2, 3)[..., None]))


def wood_panel(size=512, seed=0):
    return wood_floor((150, 95, 55), size, 3, seed)


def poster_dino(size=512):
    img = Image.new("RGB", (size, size), (250, 214, 90))
    d = ImageDraw.Draw(img)
    d.ellipse([110, 210, 400, 380], fill=(60, 160, 110))           # body
    d.ellipse([330, 120, 450, 230], fill=(60, 160, 110))           # head
    d.rectangle([370, 200, 400, 260], fill=(60, 160, 110))
    for x in (160, 220, 290, 340):
        d.rectangle([x, 350, x + 34, 440], fill=(50, 140, 95))
    d.polygon([(110, 300), (20, 270), (110, 330)], fill=(60, 160, 110))
    d.ellipse([400, 150, 418, 168], fill=(20, 20, 20))
    for i, x in enumerate(range(170, 340, 40)):
        d.polygon([(x, 220), (x + 20, 170), (x + 40, 220)], fill=(240, 120, 60))
    return img


def sky_night(size=512, seed=0):
    r = np.random.default_rng(seed)
    y = np.linspace(0, 1, size)[:, None]
    top, bot = np.array([8, 12, 32]) / 255, np.array([32, 44, 84]) / 255
    g = top + (bot - top) * y[..., None]
    img = np.repeat(g, size, 1)
    m = r.random((size, size)) > 0.9975
    img[m] = 0.9
    return to_img(img)


def tyre_track(size=256):
    """Two soft dark ruts for the pram tracks decal (alpha)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x in (70, 186):
        d.rectangle([x - 10, 0, x + 10, size], fill=(28, 40, 24, 170))
    return img.filter(ImageFilter.GaussianBlur(3))


def moth(size=128):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([20, 40, 62, 90], fill=(230, 220, 200, 230))
    d.ellipse([66, 40, 108, 90], fill=(230, 220, 200, 230))
    d.ellipse([56, 44, 72, 100], fill=(120, 100, 80, 255))
    return img.filter(ImageFilter.GaussianBlur(1))


def fog_puff(size=256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size - 0.5
    n = noise(size, 16, 5)
    a = np.clip(1 - np.hypot(x, y * 1.6) * 2.1, 0, 1) ** 1.6 * (0.6 + 0.4 * n)
    rgba = np.dstack([np.full_like(a, 0.85), np.full_like(a, 0.88), np.full_like(a, 0.95), a])
    return Image.fromarray((rgba * 255).astype(np.uint8), "RGBA")


def main():
    made = [
        save(clapboard((120, 150, 182), seed=1), "env_siding_blue.png"),
        save(clapboard((226, 214, 186), seed=2), "env_siding_cream.png"),
        save(clapboard((140, 166, 130), seed=3), "env_siding_sage.png"),
        save(clapboard((196, 112, 92), seed=4), "env_siding_brick_red.png"),
        save(clapboard((236, 236, 230), seed=5), "env_trim_white.png"),
        save(shingles((70, 66, 70), seed=6), "env_roof_grey.png"),
        save(shingles((96, 58, 44), seed=7), "env_roof_brown.png"),
        save(asphalt(seed=8), "env_asphalt.png"),
        save(concrete(seed=9), "env_concrete.png"),
        save(grass(seed=10), "env_grass.png"),
        save(bark(seed=11), "env_bark.png"),
        save(leaves((70, 118, 48), seed=12), "env_leaves_green.png"),
        save(leaves((176, 96, 40), seed=13), "env_leaves_autumn.png"),
        save(wood_floor((176, 124, 80), seed=14), "env_floor_wood.png"),
        save(wallpaper((170, 196, 214), (150, 178, 200), seed=15), "env_wallpaper_blue.png"),
        save(stripes((224, 90, 70), (246, 226, 190)), "env_quilt_stripes.png"),
        save(wood_panel(seed=16), "env_wood_panel.png"),
        save(poster_dino(), "env_poster_dino.png"),
        save(sky_night(seed=17), "env_sky_night.png"),
        save(tyre_track(), "env_pram_tracks.png"),
        save(moth(), "env_moth.png"),
        save(fog_puff(), "env_fog.png"),
        save(to_img(fabric_base(512, (236, 230, 214), 0.05, 18)), "env_curtain.png"),
    ]
    print(f"{len(made)} env textures -> {OUT}")


if __name__ == "__main__":
    main()
