"""Character design sheets rendered with the real engine (Remotion + R3F + Three.js, 360x640 stills).

python -m pipeline.assets.design_sheets            # plan -> render (node) -> compose
Writes docs/characters/<name>.jpg (sheets) and output/previews/sheets/*.png (raw stills, gitignored).
"""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "output" / "previews" / "sheets"
DOCS = ROOT / "docs" / "characters"
TURN = [(0, "front"), (45, "45°"), (90, "side"), (180, "back")]

HUMAN_EXPR = ["neutral", "smile", "laugh", "shock", "scared", "cry", "angry", "sleep"]
DOG_EXPR = [("neutral", None, 0), ("happy", "wag", 0.1), ("alert", None, 0), ("angry", "bark", 0.13),
            ("scared", None, 0), ("sleep", None, 0), ("sad", None, 0), ("love", None, 0)]

CHARS = {
    "mailman": dict(title="The Night Mailman", expr=None, turn_light="studio",
                    poses=[("frame-0 look (night, pram)", dict(clip="stand_pram", clipTime=0.5, lighting="night", attach="pram", view=15)),
                           ("push (night)", dict(clip="push", clipTime=0.6, lighting="night", attach="pram", view=60)),
                           ("lean down", dict(clip="lean_down", clipTime=1.4, view=30)),
                           ("idle", dict(clip="stand_pram", clipTime=1.0, view=-30))]),
    "dad": dict(title="Dad", expr="human",
                poses=[("lift carrier (start)", dict(clip="lift", clipTime=0.0, expression="smile", view=30)),
                       ("carry", dict(clip="carry", clipTime=0.3, expression="grin", view=30)),
                       ("walk", dict(clip="walk", clipTime=0.25, expression="smile", view=40)),
                       ("cheer", dict(clip="cheer", clipTime=0.25, expression="laugh", view=20))]),
    "mom": dict(title="Mom", expr="human",
                poses=[("wave", dict(clip="wave", clipTime=0.25, expression="grin", view=25)),
                       ("idle", dict(clip="idle", clipTime=1.0, expression="smile", view=30)),
                       ("walk", dict(clip="walk", clipTime=0.25, expression="talk", view=40)),
                       ("cower", dict(clip="cower", clipTime=0.5, expression="scared", view=20))]),
    "baby": dict(title="Newborn", expr="baby",
                 poses=[("shot 5: puppy lifts head beside baby", dict(asset="carrier", attach="carrier_baby_puppy", view=20, framing="wide", elevation=55,
                                                              clip="head_lift", clipTime=1.2, expression="puppy")),
                        ("carrier, top-down (both asleep)", dict(asset="carrier", attach="carrier_baby_puppy", view=0, framing="wide", elevation=85,
                                                                 clip="lie", clipTime=0.4, expression="sleep")),
                        ("sleep", dict(clip="sleep", clipTime=0.5, expression="sleep", view=30)),
                        ("wiggle", dict(clip="wiggle", clipTime=0.15, expression="laugh", view=30))]),
    "beagle": dict(title="Beagle (window dog)", expr="dog",
                   poses=[("bark", dict(clip="bark", clipTime=0.13, expression="angry", view=40)),
                          ("paws up (window)", dict(clip="paws_up", clipTime=0.5, expression="alert", view=60)),
                          ("frozen / scared", dict(clip="idle", clipTime=0.0, expression="scared", view=30)),
                          ("sit", dict(clip="sit", clipTime=0.5, expression="happy", view=40))]),
    "golden_puppy": dict(title="Golden puppy", expr="dog",
                         poses=[("curled asleep", dict(clip="lie", clipTime=0.5, expression="sleep", view=40)),
                                ("head lift", dict(clip="head_lift", clipTime=1.4, expression="puppy", view=30)),
                                ("tail wag", dict(clip="wag", clipTime=0.1, expression="happy", view=60)),
                                ("sit", dict(clip="sit", clipTime=0.5, expression="puppy", view=30))]),
}
BUST = {"human": ["neutral", "smile", "shock", "cry"], "baby": ["sleep", "smile", "cry", "shock"],
        "dog": ["neutral", "happy", "angry", "scared"]}
BREEDS = ["beagle", "golden_puppy", "golden_adult", "labrador_black", "basset", "chihuahua"]


def plan():
    jobs = []
    for name, c in CHARS.items():
        default_expr = {"human": "smile", "dog": "neutral", "baby": "sleep", None: "neutral"}[c["expr"]]
        if name == "golden_puppy":
            default_expr = "puppy"
        for v, lab in TURN:
            jobs.append(dict(id=f"{name}_turn_{v}", props=dict(asset=name, view=v, framing="full", expression=default_expr,
                                                                 lighting=c.get("turn_light", "studio"), attach="none")))
        if c["expr"] in ("human", "baby"):
            names = HUMAN_EXPR if c["expr"] == "human" else ["sleep", "smile", "laugh", "cry", "shock", "neutral", "sob", "worried"]
            for e in names:
                jobs.append(dict(id=f"{name}_expr_{e}", props=dict(asset=name, view=0, framing="head", expression=e)))
        elif c["expr"] == "dog":
            for e, clip, t in DOG_EXPR:
                if name == "golden_puppy" and e == "alert":
                    e = "puppy"
                p = dict(asset=name, view=0, framing="head", expression=e)
                if clip:
                    p.update(clip=clip, clipTime=t)
                jobs.append(dict(id=f"{name}_expr_{e}", props=p))
        if c["expr"]:
            for e in BUST[c["expr"]]:
                if name == "golden_puppy" and e == "neutral":
                    e = "puppy"
                jobs.append(dict(id=f"{name}_bust_{e}", props=dict(asset=name, view=15, framing="bust", expression=e)))
        for i, (lab, p) in enumerate(c["poses"]):
            props = dict(asset=name, framing="full", lighting="studio", attach="none")
            props.update({k: v for k, v in p.items() if k != "top"})
            jobs.append(dict(id=f"{name}_pose_{i}", props=props))
    for b in BREEDS:
        jobs.append(dict(id=f"rig_{b}_side", props=dict(asset=b, view=90, framing="full", expression="neutral")))
        jobs.append(dict(id=f"rig_{b}_sit", props=dict(asset=b, view=35, framing="full", expression="happy", clip="sit", clipTime=0.5)))
        jobs.append(dict(id=f"rig_{b}_bark", props=dict(asset=b, view=35, framing="full", expression="angry", clip="bark", clipTime=0.13)))
        jobs.append(dict(id=f"rig_{b}_lie", props=dict(asset=b, view=35, framing="full", expression="sleep", clip="lie", clipTime=0.5)))
    return jobs


def font(size):
    for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def tile(id_, w, h, crop_square=False):
    im = Image.open(RAW / f"{id_}.png").convert("RGB")
    if crop_square:
        im = im.crop((0, 140, 360, 500))
    return im.resize((w, h), Image.LANCZOS)


def compose(name, c):
    W = 1440
    tw, th = 360, 640
    ew = 180
    F, f2 = font(30), font(16)
    expr_ids = sorted(RAW.glob(f"{name}_expr_*.png"))
    bust_ids = sorted(RAW.glob(f"{name}_bust_*.png"))
    bh = 300
    rows_h = 70 + (th + 34) + ((ew + 34) if expr_ids else 0) + ((bh + 34) if bust_ids else 0) + (th + 34) + 40
    S = Image.new("RGB", (W, rows_h), (245, 242, 236))
    d = ImageDraw.Draw(S)
    d.text((24, 18), f"{c['title']}  ·  design sheet  ·  rendered in our Three.js engine (360×640 stills)", fill=(30, 30, 40), font=F)
    y = 70
    for i, (v, lab) in enumerate(TURN):
        S.paste(tile(f"{name}_turn_{v}", tw, th), (i * tw, y + 26))
        d.text((i * tw + 8, y + 4), f"TURNAROUND · {lab}", fill=(60, 60, 70), font=f2)
    y += th + 34
    if expr_ids:
        for i, p in enumerate(expr_ids[:8]):
            e = p.stem.split("_expr_")[1]
            S.paste(tile(p.stem, ew, ew, crop_square=True), (i * ew, y + 26))
            d.text((i * ew + 6, y + 4), e, fill=(60, 60, 70), font=f2)
        y += ew + 34
    if bust_ids:
        for i, p in enumerate(bust_ids[:4]):
            e = p.stem.split("_bust_")[1]
            im = Image.open(p).convert("RGB").crop((0, 40, 360, 40 + bh))    # 1:1 pixels, no scaling
            S.paste(im, (i * tw, y + 26))
            d.text((i * tw + 8, y + 4), f"AT 360p · medium shot · 1:1 px · {e}", fill=(60, 60, 70), font=f2)
        y += bh + 34
    for i, (lab, _) in enumerate(c["poses"]):
        S.paste(tile(f"{name}_pose_{i}", tw, th), (i * tw, y + 26))
        d.text((i * tw + 8, y + 4), f"POSE · {lab}", fill=(60, 60, 70), font=f2)
    DOCS.mkdir(parents=True, exist_ok=True)
    S.save(DOCS / f"{name}.jpg", quality=86, optimize=True)


def compose_rig():
    tw, th = 240, 427
    F, f2 = font(30), font(16)
    cols = ["side (rest)", "sit", "bark (jaw)", "lie"]
    S = Image.new("RGB", (len(cols) * tw + 170, 70 + len(BREEDS) * (th + 8)), (245, 242, 236))
    d = ImageDraw.Draw(S)
    d.text((24, 18), "Dog rig · one 13-bone skeleton, 6 breed specs, shared clips", fill=(30, 30, 40), font=F)
    for j, c in enumerate(cols):
        d.text((170 + j * tw + 8, 52), c, fill=(60, 60, 70), font=f2)
    for i, b in enumerate(BREEDS):
        y = 70 + i * (th + 8)
        d.text((10, y + th // 2), b, fill=(30, 30, 40), font=f2)
        for j, k in enumerate(["side", "sit", "bark", "lie"]):
            S.paste(tile(f"rig_{b}_{k}", tw, th), (170 + j * tw, y))
    S.save(DOCS / "dog_rig.jpg", quality=84, optimize=True)


BEFORE = ROOT / "output" / "previews" / "before"


def compose_compare(name, ids, title):
    """Before | after pairs for the same still ids (same camera, same props)."""
    pairs = [(i, lab) for i, lab in ids if (BEFORE / f"{i}.png").exists() and (RAW / f"{i}.png").exists()]
    if not pairs:
        return False
    tw, th = 270, 480
    F, f2 = font(28), font(16)
    S = Image.new("RGB", (len(pairs) * (2 * tw + 16), th + 96), (245, 242, 236))
    d = ImageDraw.Draw(S)
    d.text((16, 14), f"{title}: before → after (same camera and settings, rendered in our Three.js engine)", fill=(30, 30, 40), font=F)
    for k, (i, lab) in enumerate(pairs):
        x = k * (2 * tw + 16)
        for j, (src, tag) in enumerate(((BEFORE, "BEFORE"), (RAW, "AFTER"))):
            im = Image.open(src / f"{i}.png").convert("RGB").resize((tw, th), Image.LANCZOS)
            S.paste(im, (x + j * tw, 80))
            d.text((x + j * tw + 6, 58), f"{tag} · {lab}", fill=(150, 40, 40) if j == 0 else (30, 110, 50), font=f2)
    (DOCS / "compare").mkdir(parents=True, exist_ok=True)
    S.save(DOCS / "compare" / f"{name}.jpg", quality=84, optimize=True)
    return True


COMPARE = {
    "mailman": [("mailman_turn_45", "45°"), ("mailman_pose_0", "hands on pram"), ("mailman_pose_2", "lean down")],
    "dad": [("dad_turn_45", "45°"), ("dad_expr_smile", "face"), ("dad_pose_0", "lift")],
    "mom": [("mom_turn_45", "45°"), ("mom_expr_smile", "face"), ("mom_turn_180", "back")],
    "baby": [("baby_pose_0", "carrier (shot 5)"), ("baby_pose_1", "carrier top-down"), ("baby_expr_sleep", "face")],
    "beagle": [("beagle_turn_45", "45°"), ("beagle_pose_3", "sit"), ("beagle_expr_neutral", "face")],
    "golden_puppy": [("golden_puppy_turn_45", "45°"), ("golden_puppy_pose_3", "sit"), ("golden_puppy_expr_puppy", "face")],
    "dog_rig": [(f"rig_{b}_sit", f"{b} sit") for b in ("labrador_black", "basset", "chihuahua")],
}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = plan()
    (RAW / "jobs.json").write_text(json.dumps(jobs, indent=1))
    subprocess.run(["node", "scripts/render_stills.mjs", str(RAW / "jobs.json"), str(RAW)], cwd=ROOT, check=True)
    for name, c in CHARS.items():
        compose(name, c)
    compose_rig()
    for name, ids in COMPARE.items():
        compose_compare(name, ids, CHARS.get(name, {"title": "Dog rig"})["title"])
    print(f"SHEETS_OK {len(jobs)} stills -> {DOCS}")


if __name__ == "__main__":
    main()
