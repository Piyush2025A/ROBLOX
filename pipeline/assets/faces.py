"""Styled 2D decal face atlases (4x4 cells, 1024 px, RGBA), drawn at 4x and downsampled for clean edges.

Same expression names for every style (see atlas_index.json); a style changes proportions and details so
characters look individual: eye size and shape, lashes, brow weight, blush, stubble, freckles.
Designed for readability at 360x640: strokes >= ~2 px and eyes >= ~8 px tall at medium-shot scale.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

SS = 4                     # supersampling factor
C = 256 * SS               # cell size while drawing

HUMAN_STYLES = {
    # eye_rx/ry in 256-px cell units; ey = eye centre y; sep = half distance between eyes
    "dad": dict(eye_rx=15, eye_ry=21, ey=112, sep=42, brow_w=12, brow_lift=34, brow_tilt=-3, lashes=False,
                blush=None, stubble=True, freckles=False, mouth_w=30, ink=(30, 22, 20), brow_col=(58, 38, 26)),
    "mom": dict(eye_rx=17, eye_ry=24, ey=110, sep=42, brow_w=8, brow_lift=38, brow_tilt=5, lashes=True,
                blush=(240, 120, 120), stubble=False, freckles=False, mouth_w=26, ink=(34, 22, 24), brow_col=(110, 44, 30)),
    "baby": dict(eye_rx=18, eye_ry=22, ey=124, sep=38, brow_w=0, brow_lift=30, brow_tilt=0, lashes=False,
                 blush=(250, 140, 140), stubble=False, freckles=False, mouth_w=18, ink=(40, 28, 30), brow_col=(0, 0, 0)),
    "kid": dict(eye_rx=17, eye_ry=23, ey=112, sep=40, brow_w=9, brow_lift=34, brow_tilt=2, lashes=False,
                blush=(235, 130, 110), stubble=False, freckles=True, mouth_w=26, ink=(30, 22, 22), brow_col=(70, 40, 25)),
}
DOG_STYLES = {
    "dog": dict(eye_rx=20, eye_ry=24, ey=132, sep=52, brow_w=10, brow_col=(60, 36, 22)),
    "puppy": dict(eye_rx=25, eye_ry=29, ey=136, sep=50, brow_w=9, brow_col=(120, 76, 40)),
}
WHITE = (255, 255, 255, 255)
MOUTH = (150, 46, 52, 255)
TONGUE = (238, 120, 128, 255)
TEAR = (80, 168, 245, 255)


def s(v):
    return v * SS


class Pen:
    def __init__(self, st):
        self.st = st
        self.img = Image.new("RGBA", (C, C), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.ink = (*st["ink"], 255) if "ink" in st else (30, 20, 14, 255)

    def ell(self, cx, cy, rx, ry, fill=None, outline=None, w=0):
        self.d.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], fill=fill, outline=outline, width=s(w))

    def line(self, pts, w, col=None):
        col = col or self.ink
        P = [(s(x), s(y)) for x, y in pts]
        self.d.line(P, fill=col, width=s(w), joint="curve")
        for x, y in P[:1] + P[-1:]:
            r = s(w) / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col=None, n=24):
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
               for i in range(n + 1)]
        self.line(pts, w, col)

    def poly(self, pts, fill):
        self.d.polygon([(s(x), s(y)) for x, y in pts], fill=fill)

    def done(self):
        return self.img.resize((256, 256), Image.LANCZOS)


# ---------------------------------------------------------------- human parts

def eye_open(p, cx, cy, rx, ry, look=(0, 0), lashes=False, side=1):
    st = p.st
    p.ell(cx + look[0], cy + look[1], rx, ry, fill=p.ink)
    p.ell(cx + look[0] - rx * 0.32, cy + look[1] - ry * 0.38, rx * 0.36, ry * 0.3, fill=WHITE)
    p.ell(cx + look[0] + rx * 0.35, cy + look[1] + ry * 0.42, rx * 0.16, ry * 0.12, fill=WHITE)
    if lashes:
        p.arc(cx, cy - ry * 0.15, rx * 1.15, ry * 1.0, 200, 340, 6)
        ox = cx + side * rx * 1.05
        p.line([(ox, cy - ry * 0.55), (ox + side * 9, cy - ry * 0.9)], 5)
        p.line([(ox - side * 4, cy - ry * 0.85), (ox + side * 3, cy - ry * 1.25)], 5)


def eye_closed_happy(p, cx, cy, rx, w=9):
    p.arc(cx, cy + 4, rx * 1.1, rx * 0.8, 200, 340, w)


def eye_closed_down(p, cx, cy, rx, w=8, lashes=False, side=1):
    p.arc(cx, cy - 4, rx * 1.1, rx * 0.65, 20, 160, w)
    if lashes:
        p.line([(cx + side * rx * 1.0, cy + 2), (cx + side * (rx * 1.0 + 8), cy + 8)], 5)


def eye_wide(p, cx, cy, rx, ry, pupil=0.42):
    p.ell(cx, cy, rx * 1.15, ry * 1.1, fill=WHITE, outline=p.ink, w=6)
    p.ell(cx, cy + 2, rx * pupil, ry * pupil, fill=p.ink)
    p.ell(cx - 3, cy - 3, rx * 0.14, ry * 0.12, fill=WHITE)


def blush(p, st, ex, ey):
    if not st["blush"]:
        return
    for cx in ex:
        p.ell(cx, ey + 34, 17, 9, fill=(*st["blush"], 95))


def stubble(p, st):
    if not st["stubble"]:
        return
    import random
    r = random.Random(3)
    for _ in range(420):
        a = r.uniform(0, math.pi)
        rad = r.uniform(0.55, 1.0)
        x = 128 + math.cos(a) * 92 * rad
        y = 158 + math.sin(a) * 70 * rad
        if y > 148 and not (108 < x < 148 and 156 < y < 196):
            p.ell(x, y, 1.3, 1.3, fill=(80, 60, 50, 55))


def freckles(p, st, ex, ey):
    if not st["freckles"]:
        return
    for cx in ex:
        for dx, dy in ((-10, 28), (0, 34), (10, 27), (-4, 40), (7, 41)):
            p.ell(cx + dx * 0.9, ey + dy, 2.4, 2.4, fill=(170, 100, 70, 200))


def human_face(name, st):
    p = Pen(st)
    L, R, ey = 128 - st["sep"], 128 + st["sep"], st["ey"]
    rx, ry = st["eye_rx"], st["eye_ry"]
    bw, bl, bc = st["brow_w"], st["brow_lift"], st["brow_col"]
    my = ey + 62
    mw = st["mouth_w"]
    stubble(p, st)
    blush(p, st, (L - 4, R + 4), ey)
    freckles(p, st, (L - 2, R + 2), ey)
    lash = st["lashes"]

    def brows(lift_in=0, lift_out=0, angry=False):
        if not bw:
            return
        for cx, sd in ((L, -1), (R, 1)):
            yb = ey - bl
            inner = (cx - sd * 16, yb - lift_in + (12 if angry else 0))
            outer = (cx + sd * 18, yb - lift_out - st["brow_tilt"])
            p.line([inner, (cx, yb - (lift_in + lift_out) / 2 - 3 + (4 if angry else 0)), outer], bw, (*bc, 255))

    def eyes_open(look=(0, 0), scale=1.0):
        eye_open(p, L, ey, rx * scale, ry * scale, look, lash, -1)
        eye_open(p, R, ey, rx * scale, ry * scale, look, lash, 1)

    if name == "neutral":
        eyes_open(); brows(); p.line([(128 - mw * 0.45, my), (128 + mw * 0.45, my)], 9)
    elif name == "smile":
        eyes_open(); brows(2, 2); p.arc(128, my - 14, mw * 0.75, 16, 25, 155, 9)
    elif name == "grin":
        eyes_open(); brows(4, 4)
        p.d.chord([s(128 - mw), s(my - 22), s(128 + mw), s(my + 22)], 0, 180, fill=WHITE, outline=p.ink, width=s(8))
    elif name == "laugh":
        eye_closed_happy(p, L, ey, rx); eye_closed_happy(p, R, ey, rx); brows(6, 6)
        p.d.chord([s(128 - mw), s(my - 26), s(128 + mw), s(my + 26)], 0, 180, fill=MOUTH, outline=p.ink, width=s(8))
        p.d.chord([s(128 - mw * 0.55), s(my + 4), s(128 + mw * 0.55), s(my + 24)], 180, 360, fill=TONGUE)
    elif name in ("shock", "scared"):
        eye_wide(p, L, ey, rx, ry); eye_wide(p, R, ey, rx, ry); brows(14, 10)
        p.ell(128, my + 4, mw * 0.42, mw * 0.6, fill=MOUTH, outline=p.ink, w=8)
        if name == "scared":
            p.ell(R + 34, ey - 34, 9, 13, fill=TEAR)
            p.poly([(R + 26, ey - 36), (R + 42, ey - 36), (R + 34, ey - 58)], TEAR)
            p.arc(128, my + 4, mw * 0.6, 10, 200, 340, 6)
    elif name == "worried":
        eyes_open(look=(0, 3), scale=0.95); brows(12, -6)
        p.arc(128, my + 12, mw * 0.55, 12, 200, 340, 8)
    elif name == "sad":
        eyes_open(look=(0, 5), scale=0.9); brows(12, -8)
        p.arc(128, my + 14, mw * 0.6, 14, 200, 340, 9)
    elif name in ("cry", "sob"):
        eye_closed_down(p, L, ey + 4, rx, 9, lash, -1); eye_closed_down(p, R, ey + 4, rx, 9, lash, 1); brows(14, -8)
        n = 1 if name == "cry" else 3
        for cx in (L, R):
            for i in range(n):
                y = ey + 18 + i * 24
                p.ell(cx, y + 10, 8, 11, fill=TEAR)
                p.poly([(cx - 7, y + 4), (cx + 7, y + 4), (cx, y - 10)], TEAR)
        if name == "cry":
            p.arc(128, my + 14, mw * 0.55, 13, 200, 340, 9)
        else:
            p.d.chord([s(128 - mw * 0.8), s(my - 4), s(128 + mw * 0.8), s(my + 30)], 180, 360, fill=MOUTH, outline=p.ink, width=s(7))
    elif name == "angry":
        eye_open(p, L, ey + 4, rx * 0.9, ry * 0.75, (2, 0)); eye_open(p, R, ey + 4, rx * 0.9, ry * 0.75, (-2, 0)); brows(-10, 8, angry=True)
        p.d.rounded_rectangle([s(128 - mw * 0.75), s(my - 8), s(128 + mw * 0.75), s(my + 12)], radius=s(5), fill=WHITE, outline=p.ink, width=s(7))
        p.line([(128 - mw * 0.75, my + 2), (128 + mw * 0.75, my + 2)], 4)
    elif name == "sleep":
        eye_closed_down(p, L, ey + 4, rx, 8, lash, -1); eye_closed_down(p, R, ey + 4, rx, 8, lash, 1); brows(-2, -2)
        p.arc(128, my - 6, 10, 8, 20, 160, 7)
    elif name == "trance":
        for cx in (L, R):
            p.ell(cx, ey, rx * 1.05, ry * 1.05, fill=(248, 252, 255, 255), outline=(170, 200, 225, 255), w=5)
        p.line([(128 - 10, my + 2), (128 + 10, my + 2)], 7)
    elif name == "determined":
        eyes_open(scale=0.95); brows(-8, 6, angry=True); p.line([(128 - mw * 0.5, my + 2), (128 + mw * 0.5, my - 2)], 9)
    elif name == "wink":
        eye_open(p, L, ey, rx, ry, (0, 0), lash, -1); eye_closed_happy(p, R, ey, rx); brows(2, 6)
        p.arc(128, my - 14, mw * 0.75, 16, 25, 155, 9)
    elif name == "talk":
        eyes_open(); brows(4, 2)
        p.ell(128, my + 2, mw * 0.45, mw * 0.38, fill=MOUTH, outline=p.ink, w=7)
    return p.done()


# ---------------------------------------------------------------- dog parts

def dog_face(name, st):
    p = Pen(dict(st, ink=(28, 18, 12)))
    L, R, ey = 128 - st["sep"], 128 + st["sep"], st["ey"]
    rx, ry, bw, bc = st["eye_rx"], st["eye_ry"], st["brow_w"], st["brow_col"]

    def eyes(look=(0, 0), scale=1.0):
        for cx in (L, R):
            eye_open(p, cx, ey, rx * scale, ry * scale, look)

    def brows(lift_in=0, lift_out=0, angry=False):
        for cx, sd in ((L, -1), (R, 1)):
            yb = ey - ry - 14
            p.line([(cx - sd * 14, yb - lift_in + (14 if angry else 0)), (cx + sd * 14, yb - lift_out)], bw, (*bc, 255))

    if name in ("neutral", "puppy"):
        eyes(scale=1.08 if name == "puppy" else 1.0); brows(2, 0)
    elif name == "neutral_l":
        eyes(look=(-6, 0)); brows()
    elif name == "neutral_r":
        eyes(look=(6, 0)); brows()
    elif name == "happy":
        for cx in (L, R):
            eye_closed_happy(p, cx, ey, rx, 11)
        brows(6, 4)
    elif name == "alert":
        eyes(scale=1.05); brows(10, 6)
    elif name == "focused":
        eyes(scale=0.9); brows(-4, 4, angry=True)
    elif name == "angry":
        for cx in (L, R):
            eye_open(p, cx, ey + 4, rx * 0.85, ry * 0.7)
        brows(-12, 6, angry=True)
    elif name in ("scared", "wide"):
        for cx in (L, R):
            eye_wide(p, cx, ey, rx, ry, 0.38)
        if name == "scared":
            brows(16, 4)
    elif name in ("sad", "tired"):
        eyes(look=(0, 5), scale=0.92); brows(14, -6)
        if name == "tired":
            for cx in (L, R):
                p.d.rectangle([s(cx - rx * 1.3), s(ey - ry * 1.2), s(cx + rx * 1.3), s(ey - 2)], fill=(0, 0, 0, 0))
                p.line([(cx - rx * 1.05, ey - 2), (cx + rx * 1.05, ey - 2)], 8)
    elif name in ("sleep", "blink"):
        for cx in (L, R):
            eye_closed_down(p, cx, ey + 4, rx, 10)
    elif name == "love":
        for cx in (L, R):
            p.ell(cx - 10, ey - 6, 13, 13, fill=(232, 52, 88, 255)); p.ell(cx + 10, ey - 6, 13, 13, fill=(232, 52, 88, 255))
            p.poly([(cx - 22, ey - 1), (cx + 22, ey - 1), (cx, ey + 24)], (232, 52, 88, 255))
    elif name == "cloudy":
        eyes(scale=0.95)
        for cx in (L, R):
            p.ell(cx + 2, ey + 4, rx * 0.8, ry * 0.7, fill=(200, 210, 222, 175))
        brows(8, -4)
        p.ell(L - 30, ey + 34, 6, 6, fill=(175, 175, 172, 255))   # grey fleck under left eye (continuity clue)
    return p.done()


def atlas(names, fn, style):
    A = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    for i, n in enumerate(names):
        A.paste(fn(n, style), ((i % 4) * 256, (i // 4) * 256))
    return A
