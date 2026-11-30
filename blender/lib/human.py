"""Blocky humanoid builder (original design language: rounded blocks, layered clothing,
mesh-clump hair, 2D decal face) + shared 7-bone rig and action library.

Rig (all humanoids, including the Mailman): Root, Torso, Head, Arm.L, Arm.R, Leg.L, Leg.R
  - limbs point down from shoulder/hip; rotations are bone-local so clips transfer across bodies.
  - character faces -Y in Blender (+Z in Three.js); character's left is +X.
"""
import math
import random

from . import core

HUMAN_BONES = ["Root", "Torso", "Head", "Arm.L", "Arm.R", "Leg.L", "Leg.R"]


def dims(p, over=None):
    """Body dimensions from a proportion preset, with per-character overrides (individual builds)."""
    d = {
        "adult": dict(leg_h=2.0, leg_w=0.95, torso_h=2.0, torso_w=2.0, torso_d=1.0, arm_w=0.92, arm_h=2.0,
                      head=(1.3, 1.2, 1.22), neck=0.08),
        "mailman": dict(leg_h=4.6, leg_w=0.78, torso_h=3.1, torso_w=1.6, torso_d=0.9, arm_w=0.66, arm_h=4.1,
                        head=None, neck=0.25),
    }[p]
    d = dict(d, **(over or {}))
    d["hip_z"] = d["leg_h"]
    d["shoulder_z"] = d["leg_h"] + d["torso_h"]
    d["arm_x"] = d["torso_w"] / 2 + d["arm_w"] / 2 + 0.03
    d["leg_x"] = d["torso_w"] / 4 + 0.01
    return d


def rig(name, d, head_h):
    hz, sz = d["hip_z"], d["shoulder_z"]
    return core.armature(name + "_Rig", [
        ("Root", (0, 0, 0), (0, 0, 0.6), None),
        ("Torso", (0, 0, hz), (0, 0, sz), "Root"),
        ("Head", (0, 0, sz + d["neck"]), (0, 0, sz + d["neck"] + head_h), "Torso"),
        ("Arm.L", (d["arm_x"], 0, sz - d["arm_w"] * 0.45), (d["arm_x"], 0, sz - d["arm_h"]), "Torso"),
        ("Arm.R", (-d["arm_x"], 0, sz - d["arm_w"] * 0.45), (-d["arm_x"], 0, sz - d["arm_h"]), "Torso"),
        ("Leg.L", (d["leg_x"], 0, hz), (d["leg_x"], 0, 0), "Root"),
        ("Leg.R", (-d["leg_x"], 0, hz), (-d["leg_x"], 0, 0), "Root"),
    ])


def _hair(spec, d, head_c, head_s, parts):
    """Sculpted hair: a thick cap that hugs the head (face window cut out) + bent, tapered locks.
    Styles: side_part (short, swept fringe), long_curtain (long with curtain bangs), crop (short textured)."""
    style, tex = spec["style"], spec["tex"]
    m = core.material("Hair_" + tex, tex=tex, rough=0.42, color=(1, 1, 1))
    rnd = random.Random(spec.get("seed", 7))
    hx, hy, hh = head_s
    cx, cy, cz = head_c
    top = cz + hh / 2
    brow = 0.16 * hh                   # hairline height above head centre (local z)
    ear = -0.18 * hh                   # how low the sides/back come
    radii = (hx / 2 + 0.11, hy / 2 + 0.11, hh / 2 + 0.13)
    back_low = -0.42 * hh if style == "long_curtain" else ear

    def keep(x, y, z):
        if y < -0.25 * hy:                      # front: only above the hairline
            return z > brow
        if y < 0.15 * hy:                       # sides: down to ear level (sideburns)
            return z > ear
        return z > back_low                     # back
    parts.append(core.shell("hair_cap", (cx, cy + 0.03, cz + 0.07), radii, m, power=3.0, keep=keep, thickness=0.1))
    L = core.lock
    if style == "side_part":
        # crown volume + fringe swept from a part on the character's right (-X) across the forehead
        parts.append(core.shell("hair_crown", (cx + 0.06, cy - 0.05, cz + 0.2), (hx / 2 + 0.06, hy / 2 + 0.02, hh / 2 + 0.06), m,
                                power=2.4, keep=lambda x, y, z: z > 0.25 * hh, thickness=0.12))
        # swept fringe kept above the brow line (long locks cast streaky shadows across the face)
        for i, (x0, ln, w) in enumerate([(-0.32, 0.7, 0.5), (-0.12, 0.66, 0.46), (0.08, 0.6, 0.42), (0.28, 0.48, 0.36)]):
            parts.append(L(f"fringe{i}", (cx + x0, cy - hy / 2 + 0.22, top + 0.16), (0.75, -0.6, -0.1), ln, w, 0.17, m,
                           taper=0.45, curl=(0.35, -0.5), segs=6))
        for sd in (-1, 1):     # tidy sides tucked toward the back
            parts.append(L(f"side{sd}", (cx + sd * (hx / 2 + 0.05), cy - 0.15, cz + 0.42), (0, 0.6, -0.4), 0.6, 0.32, 0.16, m,
                           taper=0.4, curl=(0, -0.3)))
    elif style == "crop":
        for i in range(10):
            a = i / 10 * 2 * math.pi
            parts.append(L(f"tuft{i}", (cx + math.cos(a) * 0.35, cy + math.sin(a) * 0.32, top + 0.1),
                           (math.cos(a) * 0.4, math.sin(a) * 0.4 - 0.2, 0.6), 0.32, 0.3, 0.14, m, taper=0.2, curl=(0, -1.2)))
    elif style == "long_curtain":
        # crown volume, curtain bangs from a centre part, long locks down the back and in front of the shoulders
        parts.append(core.shell("hair_crown", (cx, cy + 0.02, cz + 0.16), (hx / 2 + 0.07, hy / 2 + 0.05, hh / 2 + 0.06), m,
                                power=2.4, keep=lambda x, y, z: z > 0.2 * hh, thickness=0.12))
        for sd in (-1, 1):
            parts.append(L(f"bang{sd}", (cx + sd * 0.08, cy - hy / 2 + 0.05, top + 0.1), (sd * 0.95, -0.3, -0.35), 0.72, 0.46, 0.15, m,
                           taper=0.5, curl=(sd * 0.45, -0.9), segs=7))
            for k, (dy, ln) in enumerate([(-0.15, 2.2), (0.2, 2.0)]):     # side curtains falling past the cheeks
                parts.append(L(f"curtain{sd}{k}", (cx + sd * (hx / 2 + 0.06), cy + dy, cz + 0.35), (sd * 0.12, -0.05, -1), ln,
                               0.4, 0.2, m, taper=0.35, curl=(sd * 0.25, 0.15), segs=8, twist=sd * 0.3))
        for i in range(7):     # back sheet of long locks
            x = (i - 3) / 3 * (hx / 2 + 0.02)
            parts.append(L(f"back{i}", (cx + x, cy + hy / 2 + 0.06, cz + 0.45), (x * 0.08, 0.15, -1), 2.25 + rnd.uniform(-0.15, 0.15),
                           0.46, 0.22, m, taper=0.4, curl=(rnd.uniform(-0.15, 0.15), 0.25), segs=8, twist=rnd.uniform(-0.3, 0.3)))


def build_human(spec):
    """spec: name, skin, top{tex, inner, open, collar}, bottom{tex}, shoes{color}, hair{style,tex}."""
    d = dims("adult", spec.get("body"))
    skin = core.material("Skin_" + spec["name"], color=tuple(spec["skin"]), rough=0.65)
    top = core.material("Top_" + spec["name"], tex=spec["top"]["tex"], rough=0.9)
    inner = core.material("Inner_" + spec["name"], tex=spec["top"].get("inner", "cotton_white.png"), rough=0.9)
    bottom = core.material("Bottom_" + spec["name"], tex=spec["bottom"]["tex"], rough=0.9)
    shoe = core.material("Shoe_" + spec["name"], color=tuple(spec["shoes"]["color"]), rough=0.6)
    sole = core.material("Sole", color=(0.92, 0.9, 0.86), rough=0.7)
    hz, sz = d["hip_z"], d["shoulder_z"]
    hx, hy, hh = d["head"]
    head_c = (0, 0, sz + d["neck"] + hh / 2)
    parts = {b: [] for b in HUMAN_BONES}
    # --- torso: inner tee, outer layer (open front = two panels), collar, hem
    T = parts["Torso"]
    tw, td, th = d["torso_w"], d["torso_d"], d["torso_h"]
    T.append(core.box("tee", (tw, td, th), (0, 0, hz + th / 2), inner, bevel=0.14))
    if spec["top"].get("open"):
        gap = 0.36
        pw = (tw - gap) / 2 + 0.06
        for s in (-1, 1):
            T.append(core.box(f"panel{s}", (pw, td + 0.1, th + 0.04), (s * (gap / 2 + pw / 2 - 0.03), 0, hz + th / 2), top, bevel=0.13))
            T.append(core.box(f"lapel{s}", (0.2, 0.08, th * 0.5), (s * (gap / 2 + 0.07), -td / 2 - 0.06, sz - th * 0.25),
                              top, bevel=0.03, rot=(0, 0.2 * s, 0)))
        T.append(core.box("back", (tw + 0.1, 0.12, th + 0.04), (0, td / 2 + 0.02, hz + th / 2), top, bevel=0.06))
    else:
        T.append(core.box("shirt", (tw + 0.08, td + 0.08, th + 0.02), (0, 0, hz + th / 2), top, bevel=0.15))
    T.append(core.box("collar", (0.95, 0.75, 0.16), (0, 0.02, sz + 0.02), inner if spec["top"].get("open") else top, bevel=0.07))
    T.append(core.box("hem", (tw + 0.14, td + 0.14, 0.18), (0, 0, hz + 0.1), top, bevel=0.07))
    # --- head + neck + face decal + hair
    H = parts["Head"]
    H.append(core.box("head", (hx, hy, hh), head_c, skin, bevel=0.3, segments=4))
    H.append(core.cylinder("neck", 0.34, 0.25, (0, 0, sz + 0.06), skin, verts=16))
    for s in (-1, 1):
        H.append(core.box(f"ear{s}", (0.12, 0.22, 0.3), (s * (hx / 2 + 0.03), 0.05, head_c[2] - 0.02), skin, bevel=0.05))
    _hair(spec["hair"], d, head_c, (hx, hy, hh), H)
    # --- arms: sleeve (layer), cuff, hand
    for side, bone in ((1, "Arm.L"), (-1, "Arm.R")):
        A = parts[bone]
        ax = side * d["arm_x"]
        aw, ah = d["arm_w"], d["arm_h"]
        sleeve_h = ah * 0.78
        A.append(core.box(f"sleeve{side}", (aw + 0.06, aw + 0.06, sleeve_h), (ax, 0, sz - sleeve_h / 2 + 0.02), top, bevel=0.14))
        A.append(core.box(f"cuff{side}", (aw + 0.12, aw + 0.12, 0.16), (ax, 0, sz - sleeve_h + 0.06), top, bevel=0.06))
        A.append(core.box(f"hand{side}", (aw * 0.88, aw * 0.88, ah - sleeve_h + 0.05), (ax, 0, sz - ah + (ah - sleeve_h) / 2), skin, bevel=0.16))
    # --- legs: trousers, cuff, shoe with sole
    for side, bone in ((1, "Leg.L"), (-1, "Leg.R")):
        L = parts[bone]
        lx = side * d["leg_x"]
        lw = d["leg_w"]
        L.append(core.box(f"pant{side}", (lw, lw, hz - 0.3), (lx, 0, 0.3 + (hz - 0.3) / 2), bottom, bevel=0.1))
        L.append(core.box(f"shoe{side}", (lw + 0.06, lw + 0.3, 0.4), (lx, -0.13, 0.2), shoe, bevel=0.14))
        L.append(core.box(f"sole{side}", (lw + 0.08, lw + 0.32, 0.1), (lx, -0.13, 0.05), sole, bevel=0.04))
    for acc in spec.get("accessories", []):
        if acc == "earrings":
            gold = core.material("Gold", color=(0.92, 0.72, 0.3), metal=1.0, rough=0.25)
            for sd in (-1, 1):
                H.append(core.torus(f"earring{sd}", 0.11, 0.025, (sd * (hx / 2 + 0.06), 0.05, head_c[2] - 0.3), gold, rot=(0, math.pi / 2, 0), minor=8))
        if acc == "watch":
            band = core.material("WatchBand", color=(0.12, 0.12, 0.13), rough=0.5)
            face = core.material("WatchFace", color=(0.85, 0.86, 0.88), metal=0.8, rough=0.2)
            ax = d["arm_x"]
            wz = sz - d["arm_h"] * 0.78 + 0.02
            parts["Arm.L"].append(core.box("watch_band", (d["arm_w"] * 0.92, d["arm_w"] * 0.92, 0.14), (ax, 0, wz - 0.1), band, bevel=0.04))
            parts["Arm.L"].append(core.box("watch_face", (0.08, 0.26, 0.22), (ax + d["arm_w"] * 0.47, 0, wz - 0.1), face, bevel=0.03))
    if spec.get("belt"):
        T.append(core.box("belt", (tw + 0.12, td + 0.12, 0.16), (0, 0, hz + 0.12),
                          core.material("Belt", tex="leather_brown.png", rough=0.5), bevel=0.05))
    arm = _finish(spec["name"], d, parts, hh, head_c, (hx, hy, hh), face=spec.get("face", "kid"))
    _attach_points(arm, d, grip=0.28)
    return arm


def _attach_points(arm, d, grip):
    """Hand grip points (rest pose, Three.js coords: x, y-up, z-forward) for prop contact in the engine."""
    import json as _json
    sz = d["shoulder_z"]
    hz = sz - d["arm_h"] + grip
    arm["attach"] = _json.dumps({"Hand.L": {"bone": "Arm.L", "pos": [d["arm_x"], hz, 0.0]},
                                 "Hand.R": {"bone": "Arm.R", "pos": [-d["arm_x"], hz, 0.0]}})


def _finish(name, d, parts, head_h, head_c, head_s, face="kid", face_size=None):
    arm = rig(name, d, head_h)
    core.bind(parts, arm)
    if face:
        fm = core.material(f"Face_{face}", tex=f"face_human_{face}_atlas.png", alpha_tex=True, rough=0.6)
        fw = face_size or head_s[0] * 0.86
        f = core.plane("Face", fw, fw, (head_c[0], head_c[1] - head_s[1] / 2 - 0.012, head_c[2] - 0.05), fm)
        f["faceAtlas"] = "human"
        f["atlasGrid"] = 4
        core.attach(f, arm, "Head")
    arm["rig"] = "humanoid_v1"
    return arm


def build_mailman(spec):
    d = dims("mailman")
    uni = core.material("Uniform", tex="wool_grey.png", rough=0.9)
    trim = core.material("UniformTrim", tex="wool_navy.png", rough=0.85)
    glove = core.material("Glove", color=(0.33, 0.34, 0.36), rough=0.8)
    boot = core.material("Boot", tex="leather_black.png", rough=0.45)
    brass = core.material("Brass", color=(0.78, 0.6, 0.28), metal=0.9, rough=0.35)
    leather = core.material("Satchel", tex="leather_brown.png", rough=0.55)
    hz, sz = d["hip_z"], d["shoulder_z"]
    parts = {b: [] for b in HUMAN_BONES}
    T = parts["Torso"]
    tw, td, th = d["torso_w"], d["torso_d"], d["torso_h"]
    T.append(core.box("coat", (tw, td, th), (0, 0, hz + th / 2), uni, bevel=0.12, taper=(1.05, 1.0)))
    T.append(core.box("coat_skirt", (tw + 0.1, td + 0.08, 0.9), (0, 0, hz + 0.2), uni, bevel=0.1, taper=(0.95, 0.95)))
    T.append(core.box("placket", (0.22, 0.06, th - 0.1), (0, -td / 2 - 0.02, hz + th / 2), trim, bevel=0.02))
    for i in range(5):
        T.append(core.cylinder(f"btn{i}", 0.07, 0.05, (0, -td / 2 - 0.06, hz + 0.45 + i * 0.55), brass, verts=12, rot=(math.pi / 2, 0, 0)))
    T.append(core.box("collar", (1.05, 0.8, 0.22), (0, 0.02, sz + 0.04), trim, bevel=0.06))
    for s in (-1, 1):
        T.append(core.box(f"epaulette{s}", (0.55, 0.62, 0.08), (s * (tw / 2 - 0.12), 0, sz - 0.02), trim, bevel=0.03))
        T.append(core.box(f"pocket{s}", (0.42, 0.06, 0.38), (s * 0.45, -td / 2 - 0.02, sz - 0.75), uni, bevel=0.04))
    # satchel: strap across chest + bag on right hip
    T.append(core.box("strap", (0.16, td + 0.14, th * 1.25), (0, 0, hz + th * 0.55), leather, bevel=0.03, rot=(0, -0.55, 0)))
    T.append(core.box("satchel", (0.85, 0.45, 0.7), (-tw / 2 - 0.05, -0.1, hz + 0.25), leather, bevel=0.08))
    T.append(core.box("flap", (0.88, 0.48, 0.32), (-tw / 2 - 0.05, -0.12, hz + 0.5), leather, bevel=0.06))
    # head: brass neck fitting + frosted porch-light globe + cap
    H = parts["Head"]
    H.append(core.cylinder("fitting", 0.36, 0.32, (0, 0, sz + 0.2), brass, verts=24, r2=0.46, bevel=0.03))
    H.append(core.cylinder("fitting_ring", 0.5, 0.08, (0, 0, sz + 0.39), brass, verts=24))
    cap = core.material("Cap", tex="wool_grey.png", rough=0.85)
    H.append(core.cylinder("cap", 0.62, 0.35, (0.05, 0.02, sz + 2.05), cap, verts=28, r2=0.72, bevel=0.04, rot=(0.12, 0.1, 0)))
    H.append(core.cylinder("cap_band", 0.635, 0.12, (0.05, 0.0, sz + 1.93), trim, verts=28, rot=(0.12, 0.1, 0)))
    H.append(core.box("cap_brim", (0.95, 0.55, 0.06), (0.05, -0.55, sz + 1.86), trim, bevel=0.03, rot=(0.25, 0.1, 0)))
    for side, bone in ((1, "Arm.L"), (-1, "Arm.R")):
        A = parts[bone]
        ax = side * d["arm_x"]
        aw, ah = d["arm_w"], d["arm_h"]
        A.append(core.box(f"sleeve{side}", (aw, aw, ah - 0.55), (ax, 0, sz - (ah - 0.55) / 2), uni, bevel=0.1))
        A.append(core.box(f"cuff{side}", (aw + 0.08, aw + 0.08, 0.2), (ax, 0, sz - ah + 0.62), trim, bevel=0.05))
        A.append(core.box(f"glove{side}", (aw * 0.95, aw * 0.95, 0.6), (ax, 0, sz - ah + 0.28), glove, bevel=0.14))
    for side, bone in ((1, "Leg.L"), (-1, "Leg.R")):
        L = parts[bone]
        lx = side * d["leg_x"]
        lw = d["leg_w"]
        L.append(core.box(f"trouser{side}", (lw, lw, hz - 0.55), (lx, 0, 0.55 + (hz - 0.55) / 2), uni, bevel=0.08))
        L.append(core.box(f"stripe{side}", (0.06, 0.12, hz - 0.7), (lx + side * lw / 2, 0, 0.6 + (hz - 0.7) / 2), trim, bevel=0.01))
        L.append(core.box(f"boot{side}", (lw + 0.1, lw + 0.4, 0.6), (lx, -0.16, 0.3), boot, bevel=0.14))
    arm = _finish("Mailman", d, parts, 1.9, None, None, face=None)
    _attach_points(arm, d, grip=0.3)
    # globe: separate emissive object so the engine can add a halo + flicker it
    gm = core.material("Globe_Glow", tex="globe_frosted.png", emission=(1.0, 0.93, 0.78), emit=3.0, rough=0.3)
    g = core.sphere("Globe_Glow", 0.82, (0, 0, sz + 1.2), gm, scale=(1, 1, 1.12), seg=32, rings=20)
    g["glow"] = 1.0
    core.attach(g, arm, "Head")
    arm["rig"] = "humanoid_v1"
    return arm


def build_baby(spec):
    """Newborn: swaddled bundle + head + beanie. Bones: Root, Torso, Head (subset of humanoid)."""
    skin = core.material("Skin_baby", color=tuple(spec["skin"]), rough=0.6)
    swaddle = core.material("Swaddle", tex="blanket_mint.png", rough=0.95)
    beanie = core.material("Beanie", tex="knit_peach.png", rough=0.95)
    parts = {"Root": [], "Torso": [], "Head": []}
    parts["Torso"].append(core.box("bundle", (0.95, 0.75, 1.5), (0, 0, 0.75), swaddle, bevel=0.32, segments=4, taper=(0.9, 0.9)))
    parts["Torso"].append(core.box("fold", (1.0, 0.8, 0.22), (0, -0.02, 1.38), swaddle, bevel=0.1, rot=(0.15, 0, 0)))
    hc = (0, -0.02, 1.85)
    parts["Head"].append(core.box("head", (0.82, 0.76, 0.78), hc, skin, bevel=0.28, segments=4))
    parts["Head"].append(core.box("beanie", (0.88, 0.82, 0.38), (0, 0.0, 2.12), beanie, bevel=0.17))
    parts["Head"].append(core.sphere("pompom", 0.13, (0, 0.05, 2.36), beanie))
    arm = core.armature("Baby_Rig", [("Root", (0, 0, 0), (0, 0, 0.3), None),
                                     ("Torso", (0, 0, 0.0), (0, 0, 1.45), "Root"),
                                     ("Head", (0, 0, 1.45), (0, 0, 2.3), "Torso")])
    core.bind(parts, arm)
    fm = core.material("Face_baby", tex="face_human_baby_atlas.png", alpha_tex=True, rough=0.6)
    f = core.plane("Face", 0.62, 0.62, (0, hc[1] - 0.39 - 0.012, hc[2] - 0.04), fm)
    f["faceAtlas"] = "human"
    f["atlasGrid"] = 4
    core.attach(f, arm, "Head")
    arm["rig"] = "baby_v1"
    return arm


# ---------------------------------------------------------------- action library (degrees, bone-local XYZ)
# Limb bones point down: +X swings the limb BACKWARD, -X FORWARD. Torso/Head point up: +X tips FORWARD.
# Both verified by test renders (docs/characters/README.md).

def actions_humanoid(arm, kind="adult"):
    A = core.action
    swing, arm_sw = (28, 24) if kind == "adult" else (20, 14)
    A(arm, "idle", {"Torso": [(1, (0, 0, 0)), (25, (1.5, 0, 0)), (49, (0, 0, 0))],
                    "Head": [(1, (0, 0, -3)), (25, (2, 0, 3)), (49, (0, 0, -3))],
                    "Arm.L": [(1, (0, 0, 3)), (25, (2, 0, 5)), (49, (0, 0, 3))],
                    "Arm.R": [(1, (0, 0, -3)), (25, (2, 0, -5)), (49, (0, 0, -3))]}, 49)
    A(arm, "walk", {"Leg.L": [(1, (-swing, 0, 0)), (13, (swing, 0, 0)), (25, (-swing, 0, 0))],
                    "Leg.R": [(1, (swing, 0, 0)), (13, (-swing, 0, 0)), (25, (swing, 0, 0))],
                    "Arm.L": [(1, (arm_sw, 0, 2)), (13, (-arm_sw, 0, 2)), (25, (arm_sw, 0, 2))],
                    "Arm.R": [(1, (-arm_sw, 0, -2)), (13, (arm_sw, 0, -2)), (25, (-arm_sw, 0, -2))],
                    "Torso": [(1, (2, 0, 3)), (13, (2, 0, -3)), (25, (2, 0, 3))]}, 25,
      loc_keys={"Root": [(1, (0, 0, 0)), (7, (0, 0.06, 0)), (13, (0, 0, 0)), (19, (0, 0.06, 0)), (25, (0, 0, 0))]})
    if kind == "mailman":
        # Sign convention (verified by render): Torso/Head +X tips FORWARD; limbs -X swing FORWARD.
        # Arms reach forward ~34 deg so both gloves rest on the pram handle (engine aligns the pram to Hand.L/R).
        grip = {"Arm.L": [(1, (-34, 0, -3)), (25, (-33, 0, -3)), (49, (-34, 0, -3))],
                "Arm.R": [(1, (-34, 0, 3)), (25, (-33, 0, 3)), (49, (-34, 0, 3))]}
        A(arm, "push", {**grip, "Leg.L": [(1, (-12, 0, 0)), (25, (12, 0, 0)), (49, (-12, 0, 0))],
                        "Leg.R": [(1, (12, 0, 0)), (25, (-12, 0, 0)), (49, (12, 0, 0))],
                        "Torso": [(1, (7, 0, 0)), (25, (8, 0, 0)), (49, (7, 0, 0))],
                        "Head": [(1, (10, 0, 0)), (25, (12, 0, 3)), (49, (10, 0, 0))]}, 49)
        A(arm, "stand_pram", {**grip, "Torso": [(1, (5, 0, 0)), (49, (5, 0, 0))],
                              "Head": [(1, (8, 0, -5)), (25, (10, 0, 5)), (49, (8, 0, -5))]}, 49)
        # bow forward from the hips toward something low; arms reach forward-down, globe looks down
        A(arm, "lean_down", {"Torso": [(1, (0, 0, 0)), (24, (36, 0, 0)), (36, (38, 0, 0))],
                             "Head": [(1, (0, 0, 0)), (24, (16, 0, 0)), (36, (18, 0, 0))],
                             "Arm.L": [(1, (0, 0, 2)), (24, (-60, 0, -4)), (36, (-62, 0, -4))],
                             "Arm.R": [(1, (0, 0, -2)), (24, (-60, 0, 4)), (36, (-62, 0, 4))],
                             "Leg.L": [(1, (0, 0, 0)), (36, (6, 0, 0))], "Leg.R": [(1, (0, 0, 0)), (36, (6, 0, 0))]}, 36)
        return
    A(arm, "wave", {"Arm.R": [(1, (0, 0, -150)), (7, (0, 0, -165)), (13, (0, 0, -140)), (19, (0, 0, -165)), (25, (0, 0, -150))],
                    "Head": [(1, (0, 0, -6)), (25, (0, 0, -6))], "Torso": [(1, (0, 0, -2)), (25, (0, 0, -2))]}, 25)
    A(arm, "carry", {"Arm.L": [(1, (-72, 0, -8)), (25, (-70, 0, -8))], "Arm.R": [(1, (-72, 0, 8)), (25, (-70, 0, 8))],
                     "Torso": [(1, (-3, 0, 0)), (25, (-3, 0, 0))], "Head": [(1, (12, 0, 0)), (25, (10, 0, 0))]}, 25)
    A(arm, "lift", {"Arm.L": [(1, (-20, 0, -6)), (18, (-75, 0, -8)), (36, (-72, 0, -8))],
                    "Arm.R": [(1, (-20, 0, 6)), (18, (-75, 0, 8)), (36, (-72, 0, 8))],
                    "Torso": [(1, (24, 0, 0)), (18, (8, 0, 0)), (36, (-3, 0, 0))],
                    "Head": [(1, (18, 0, 0)), (36, (10, 0, 0))]}, 36)
    A(arm, "cheer", {"Arm.L": [(1, (0, 0, 160)), (7, (0, 0, 172)), (13, (0, 0, 160))],
                     "Arm.R": [(1, (0, 0, -160)), (7, (0, 0, -172)), (13, (0, 0, -160))],
                     "Head": [(1, (-10, 0, 0)), (13, (-10, 0, 0))]}, 13,
      loc_keys={"Root": [(1, (0, 0, 0)), (7, (0, 0.3, 0)), (13, (0, 0, 0))]})
    A(arm, "cower", {"Arm.L": [(1, (-120, 0, -35)), (25, (-118, 0, -32))], "Arm.R": [(1, (-120, 0, 35)), (25, (-118, 0, 32))],
                     "Torso": [(1, (12, 0, 0)), (25, (12, 0, 0))], "Head": [(1, (8, 0, 0)), (25, (8, 0, 0))],
                     "Leg.L": [(1, (-10, 0, 0)), (25, (-10, 0, 0))]}, 25)
    A(arm, "point", {"Arm.R": [(1, (-90, 0, 0)), (25, (-88, 0, 0))], "Head": [(1, (0, 0, -10)), (25, (0, 0, -10))]}, 25)


def actions_baby(arm):
    core.action(arm, "sleep", {"Torso": [(1, (0, 0, 0)), (25, (1.5, 0, 0)), (49, (0, 0, 0))],
                               "Head": [(1, (0, 0, -4)), (25, (2, 0, -6)), (49, (0, 0, -4))]}, 49)
    core.action(arm, "wiggle", {"Torso": [(1, (0, -4, 0)), (7, (0, 4, 0)), (13, (0, -4, 0))],
                                "Head": [(1, (0, 0, -8)), (7, (0, 0, 8)), (13, (0, 0, -8))]}, 13)
