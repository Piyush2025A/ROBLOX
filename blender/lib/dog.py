"""Reusable quadruped rig + breed builder.

One skeleton for every breed (same bone names; proportions come from the breed spec):
  Root, Body, Neck, Head, Jaw, Ear.L, Ear.R, Tail1, Tail2, Leg.FL, Leg.FR, Leg.BL, Leg.BR
Body bone runs hips -> chest so the dog pivots at the hips (sit / paws-up). Limbs point down.
Coat patterns are face-corner vertex colours (crisp blocky patches) multiplied with a shared fur texture,
so a new breed is a JSON spec, not new art. Eyes/brows are a swappable decal ("Face", dog atlas);
mouth opening is real geometry on the Jaw bone.
"""
import math

from mathutils import Vector

from . import core

DOG_BONES = ["Root", "Body", "Neck", "Head", "Jaw", "Ear.L", "Ear.R", "Tail1", "Tail2",
             "Leg.FL", "Leg.FR", "Leg.BL", "Leg.BR"]


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def pattern_fn(spec, region):
    """Return fn(world_centre, normal) -> rgb implementing the breed's coat pattern for a body region."""
    c = {k: _hex(v) for k, v in spec["colors"].items()}
    pat = spec.get("pattern", "solid")
    g = spec["_geom"]

    def fn(p, n):
        base = c["base"]
        rel_z = (p.z - g["body_bottom"]) / max(g["body_h"], 1e-3)       # 0 belly .. 1 back
        if pat == "tricolor_saddle":                                     # beagle-type
            if region == "body":
                if rel_z > 0.62 and n.z > -0.2 and abs(p.y - g["body_cy"]) < g["body_l"] * 0.38:
                    return c["saddle"]
                if rel_z < 0.3 or (n.y < -0.6 and p.z < g["body_top"] - 0.2):
                    return c["white"]
                return base
            if region == "head":
                if p.x * 0 + abs(p.x) < g["head_w"] * 0.16 and p.z > g["head_cz"] - 0.05:
                    return c["white"]                                     # blaze stripe
                return base
            if region in ("muzzle", "jaw", "leg_low", "chest"):
                return c["white"]
            if region == "tail_tip":
                return c["white"]
            if region == "ear":
                return c.get("ear", base)
            return base
        if pat == "solid_lightbelly":
            if region in ("body",) and rel_z < 0.28:
                return c.get("belly", base)
            if region == "muzzle":
                return c.get("muzzle", base)
            if region in ("leg_low",):
                return c.get("paws", base)
            if region == "ear":
                return c.get("ear", base)
            return base
        if pat == "tan_points":
            if region in ("muzzle", "jaw", "leg_low"):
                return c["points"]
            if region == "body" and rel_z < 0.25:
                return c["points"]
            return base
        return base
    return fn


def build_dog(spec):
    s = spec
    B = s["body"]            # [width (X), length (Y), height (Z)]
    leg_h, leg_w = s["legs"]["h"], s["legs"]["w"]
    body_w, body_l, body_h = B
    body_z = leg_h + body_h / 2 - 0.05
    hip_y, chest_y = body_l / 2 - 0.15, -body_l / 2 + 0.15
    head_w, head_d, head_h = s["head"]
    neck_len, neck_w = s["neck"]["len"], s["neck"]["w"]
    neck_ang = math.radians(s["neck"].get("angle", 35))
    neck_base = Vector((0, chest_y - 0.05, body_z + body_h * 0.25))
    neck_top = neck_base + Vector((0, -math.sin(neck_ang) * neck_len, math.cos(neck_ang) * neck_len))
    head_c = neck_top + Vector((0, -head_d * 0.25, head_h * 0.3))
    mz_l, mz_w, mz_h = s["muzzle"]
    muzzle_c = head_c + Vector((0, -head_d / 2 - mz_l / 2 + 0.06, -head_h * 0.22))
    s["_geom"] = dict(body_bottom=body_z - body_h / 2, body_h=body_h, body_top=body_z + body_h / 2, body_cy=0,
                      body_l=body_l, head_w=head_w, head_cz=head_c.z)

    fur = core.material("Fur_" + s["name"], tex="fur_detail.png", vcol=True, rough=0.9, color=(1, 1, 1))
    nose_m = core.material("Nose", color=_hex(s["colors"].get("nose", "#1d1714")), rough=0.35)
    mouth_m = core.material("MouthInside", color=(0.35, 0.1, 0.12), rough=0.6)
    tongue_m = core.material("Tongue", color=(0.92, 0.45, 0.52), rough=0.5)
    collar_m = core.material("Collar_" + s["name"], color=_hex(s.get("collar", "#b3262a")), rough=0.5)
    tag_m = core.material("Tag", color=(0.85, 0.75, 0.35), metal=0.9, rough=0.3)
    parts = {b: [] for b in DOG_BONES}

    def P(bone, region, ob):
        core.paint(ob, pattern_fn(s, region))
        parts[bone].append(ob)
        return ob

    cuts = 3 if s.get("pattern") == "tricolor_saddle" else 0
    P("Body", "body", core.box("body", (body_w, body_l, body_h), (0, 0, body_z), fur, bevel=min(0.3, body_h * 0.35), cuts=cuts, segments=3))
    P("Body", "chest", core.box("chest", (body_w * 0.92, 0.35, body_h * 0.75), (0, chest_y - 0.12, body_z - body_h * 0.08), fur, bevel=0.15))
    # neck + collar
    nk = core.box("neck", (neck_w, neck_w * 0.9, neck_len + 0.25), ((neck_base + neck_top) / 2), fur, bevel=neck_w * 0.3, rot=(-neck_ang, 0, 0))
    P("Neck", "neck", nk)
    cpos = neck_base + (neck_top - neck_base) * 0.55
    parts["Neck"].append(core.box("collar", (neck_w + 0.1, neck_w * 0.9 + 0.1, 0.16), cpos, collar_m, bevel=0.05, rot=(-neck_ang, 0, 0)))
    if s.get("tag", True):
        parts["Neck"].append(core.cylinder("tag", 0.09, 0.03, cpos + Vector((0, -neck_w * 0.5 - 0.07, -0.16)), tag_m, verts=12, rot=(math.pi / 2, 0, 0)))
    # head, brow ridge, cheeks
    P("Head", "head", core.box("head", (head_w, head_d, head_h), head_c, fur, bevel=min(0.26, head_h * 0.3), cuts=2 if cuts else 0, segments=3))
    # muzzle (upper), nose, mouth interior, jaw + tongue on Jaw bone
    P("Head", "muzzle", core.box("muzzle", (mz_w, mz_l, mz_h), muzzle_c + Vector((0, 0, mz_h * 0.12)), fur, bevel=min(0.12, mz_h * 0.35)))
    parts["Head"].append(core.box("nose", (mz_w * 0.48, 0.18, mz_h * 0.36), muzzle_c + Vector((0, -mz_l / 2 - 0.04, mz_h * 0.34)), nose_m, bevel=0.07))
    parts["Head"].append(core.box("mouth", (mz_w * 0.84, mz_l * 0.8, mz_h * 0.25), muzzle_c + Vector((0, -0.02, -mz_h * 0.3)), mouth_m, bevel=0.04))
    jaw_hinge = muzzle_c + Vector((0, mz_l / 2 - 0.02, -mz_h * 0.3))
    P("Jaw", "jaw", core.box("jaw", (mz_w * 0.92, mz_l * 0.92, mz_h * 0.34), muzzle_c + Vector((0, -0.02, -mz_h * 0.48)), fur, bevel=0.07))
    parts["Jaw"].append(core.box("tongue", (mz_w * 0.55, mz_l * 0.7, 0.07), muzzle_c + Vector((0, -0.06, -mz_h * 0.3)), tongue_m, bevel=0.03))
    # ears
    et = s["ears"]["type"]
    ew, el, ed = s["ears"]["size"]           # width, length, thickness
    for side, bone in ((1, "Ear.L"), (-1, "Ear.R")):
        ex = side * (head_w / 2 + ed / 2 - 0.02)
        if et == "flop":        # hang down the side of the head
            ob = core.box(f"ear{side}", (ed, ew, el), (ex, head_c.y + 0.05, head_c.z + head_h / 2 - el / 2 - 0.02), fur, bevel=min(0.1, ed * 0.45))
        elif et == "prick":     # upright triangle: wide base, narrow tip, splayed outward
            ob = core.box(f"ear{side}", (ew, max(ed, 0.14), el), (side * head_w * 0.3, head_c.y + 0.12, head_c.z + head_h / 2 + el / 2 - 0.1), fur,
                          bevel=0.04, segments=2, taper=(0.2, 0.6), rot=(0, side * 0.3, 0))
        else:                   # "fold": short, folded forward at the top
            ob = core.box(f"ear{side}", (ew, ed, el), (side * head_w * 0.36, head_c.y + 0.02, head_c.z + head_h / 2 + 0.02), fur,
                          bevel=min(0.06, ed * 0.45), rot=(0.9, side * -0.3, 0))
        P(bone, "ear", ob)
    # tail: two segments
    tl, tw = s["tail"]["len"], s["tail"]["w"]
    t_ang = math.radians(s["tail"].get("angle", 45))
    t0 = Vector((0, body_l / 2 - 0.05, body_z + body_h * 0.3))
    t1 = t0 + Vector((0, math.cos(t_ang) * tl / 2, math.sin(t_ang) * tl / 2))
    t2 = t1 + Vector((0, math.cos(t_ang + 0.35) * tl / 2, math.sin(t_ang + 0.35) * tl / 2))
    P("Tail1", "tail", core.box("tail1", (tw, tw, tl / 2 + 0.1), (t0 + t1) / 2, fur, bevel=tw * 0.4, rot=(-(math.pi / 2 - t_ang), 0, 0)))
    P("Tail2", "tail_tip", core.box("tail2", (tw * 0.85, tw * 0.85, tl / 2 + 0.06), (t1 + t2) / 2, fur, bevel=tw * 0.4, rot=(-(math.pi / 2 - t_ang - 0.35), 0, 0)))
    # legs: upper (coat) + lower (sock region) + paw
    leg_pos = {"Leg.FL": (body_w / 2 - leg_w / 2 + 0.02, chest_y), "Leg.FR": (-(body_w / 2 - leg_w / 2 + 0.02), chest_y),
               "Leg.BL": (body_w / 2 - leg_w / 2 + 0.02, hip_y), "Leg.BR": (-(body_w / 2 - leg_w / 2 + 0.02), hip_y)}
    top_z = body_z - body_h * 0.2
    for bone, (lx, ly) in leg_pos.items():
        up_h = (top_z - 0.0) * 0.55
        P(bone, "leg", core.box(f"{bone}_up", (leg_w, leg_w * 1.05, up_h + 0.2), (lx, ly, top_z - up_h / 2 + 0.05), fur, bevel=leg_w * 0.3))
        lo_h = top_z - up_h
        P(bone, "leg_low", core.box(f"{bone}_lo", (leg_w * 0.92, leg_w * 0.95, lo_h + 0.05), (lx, ly, lo_h / 2 + 0.04), fur, bevel=leg_w * 0.28))
        P(bone, "leg_low", core.box(f"{bone}_paw", (leg_w * 1.05, leg_w * 1.25, 0.16), (lx, ly - 0.06, 0.08), fur, bevel=0.07))

    arm = core.armature(s["name"] + "_Rig", [
        ("Root", (0, 0, 0), (0, 0, 0.4), None),
        ("Body", (0, hip_y, body_z), (0, chest_y, body_z), "Root"),
        ("Neck", tuple(neck_base), tuple(neck_top), "Body"),
        ("Head", tuple(neck_top), tuple(head_c + Vector((0, -head_d / 2, 0))), "Neck"),
        ("Jaw", tuple(jaw_hinge), tuple(jaw_hinge + Vector((0, -mz_l, 0))), "Head"),
        ("Ear.L", (head_w / 2, head_c.y, head_c.z + head_h / 2), (head_w / 2, head_c.y, head_c.z + head_h / 2 - max(el, 0.3)), "Head"),
        ("Ear.R", (-head_w / 2, head_c.y, head_c.z + head_h / 2), (-head_w / 2, head_c.y, head_c.z + head_h / 2 - max(el, 0.3)), "Head"),
        ("Tail1", tuple(t0), tuple(t1), "Body"),
        ("Tail2", tuple(t1), tuple(t2), "Tail1"),
        *[(b, (lx, ly, top_z), (lx, ly, 0.0), "Body") for b, (lx, ly) in leg_pos.items()],
    ])
    core.bind(parts, arm)
    fm = core.material("Face_Dog", tex="face_dog_atlas.png", alpha_tex=True, rough=0.6)
    fw = head_w * 0.9
    f = core.plane("Face", fw, fw, (head_c.x, head_c.y - head_d / 2 - 0.012, head_c.z + head_h * 0.26), fm)
    f["faceAtlas"] = "dog"
    f["atlasGrid"] = 4
    core.attach(f, arm, "Head")
    arm["rig"] = "quadruped_v1"
    arm["breed"] = s["name"]
    s["_rig_geom"] = dict(leg_h=leg_h, body_z=body_z, body_l=body_l, top_z=top_z)
    return arm


# ---------------------------------------------------------------- shared dog action library
# Same names and bone-local rotations for every breed; root offsets scale with leg length.
# Sign convention (verified by render): +X on Body pitches the chest up; +X on Neck/Head lowers the head.

def actions_dog(arm, spec):
    A = core.action
    g = spec["_rig_geom"]
    leg = g["top_z"]
    ear = 12 if spec["ears"]["type"] == "flop" else 6
    A(arm, "idle", {"Tail1": [(1, (0, 0, -12)), (13, (0, 0, 12)), (25, (0, 0, -12)), (37, (0, 0, 12)), (49, (0, 0, -12))],
                    "Head": [(1, (0, 0, 0)), (25, (3, 0, 4)), (49, (0, 0, 0))],
                    "Body": [(1, (0, 0, 0)), (25, (0, 0.8, 0)), (49, (0, 0, 0))]}, 49)
    A(arm, "bark", {"Jaw": [(1, (0, 0, 0)), (4, (28, 0, 0)), (7, (0, 0, 0)), (13, (0, 0, 0)), (16, (30, 0, 0)), (19, (0, 0, 0)), (25, (0, 0, 0))],
                    "Head": [(1, (0, 0, 0)), (4, (-10, 0, 0)), (8, (2, 0, 0)), (13, (0, 0, 0)), (16, (-12, 0, 0)), (20, (2, 0, 0)), (25, (0, 0, 0))],
                    "Neck": [(1, (0, 0, 0)), (4, (-4, 0, 0)), (16, (-5, 0, 0)), (25, (0, 0, 0))],
                    "Ear.L": [(1, (0, 0, 0)), (4, (0, -ear, 0)), (8, (0, ear * 0.5, 0)), (16, (0, -ear, 0)), (25, (0, 0, 0))],
                    "Ear.R": [(1, (0, 0, 0)), (4, (0, ear, 0)), (8, (0, -ear * 0.5, 0)), (16, (0, ear, 0)), (25, (0, 0, 0))],
                    "Tail1": [(1, (-10, 0, 0)), (25, (-10, 0, 0))]}, 25)
    A(arm, "wag", {"Tail1": [(1, (0, 0, -25)), (4, (0, 0, 25)), (7, (0, 0, -25)), (10, (0, 0, 25)), (13, (0, 0, -25))],
                   "Tail2": [(1, (0, 0, -15)), (4, (0, 0, 15)), (7, (0, 0, -15)), (10, (0, 0, 15)), (13, (0, 0, -15))],
                   "Body": [(1, (0, -2, 0)), (7, (0, 2, 0)), (13, (0, -2, 0))]}, 13)
    sw = 22
    A(arm, "walk", {"Leg.FL": [(1, (-sw, 0, 0)), (9, (sw, 0, 0)), (17, (-sw, 0, 0))],
                    "Leg.BR": [(1, (-sw, 0, 0)), (9, (sw, 0, 0)), (17, (-sw, 0, 0))],
                    "Leg.FR": [(1, (sw, 0, 0)), (9, (-sw, 0, 0)), (17, (sw, 0, 0))],
                    "Leg.BL": [(1, (sw, 0, 0)), (9, (-sw, 0, 0)), (17, (sw, 0, 0))],
                    "Head": [(1, (2, 0, 0)), (5, (-2, 0, 0)), (9, (2, 0, 0)), (13, (-2, 0, 0)), (17, (2, 0, 0))],
                    "Tail1": [(1, (0, 0, -15)), (9, (0, 0, 15)), (17, (0, 0, -15))]}, 17)
    # sit: body pitches up around the hips, hips drop, rear legs fold forward, front legs stay vertical
    A(arm, "sit", {"Body": [(1, (34, 0, 0)), (25, (34, 0, 0))],
                   "Leg.FL": [(1, (34, 0, 0)), (25, (34, 0, 0))], "Leg.FR": [(1, (34, 0, 0)), (25, (34, 0, 0))],
                   "Leg.BL": [(1, (-62, 0, 0)), (25, (-62, 0, 0))], "Leg.BR": [(1, (-62, 0, 0)), (25, (-62, 0, 0))],
                   "Neck": [(1, (34, 0, 0)), (25, (34, 0, 0))], "Head": [(1, (6, 0, 0)), (25, (6, 0, 0))],
                   "Tail1": [(1, (40, 0, 0)), (25, (40, 0, 0))]}, 25,
      loc_keys={"Root": [(1, (0, -leg * 0.42, 0)), (25, (0, -leg * 0.42, 0))]})
    # lie: chest and hips down, legs tucked (front forward, rear back), head resting
    A(arm, "lie", {"Leg.FL": [(1, (-82, 0, 0)), (49, (-82, 0, 0))], "Leg.FR": [(1, (-82, 0, 0)), (49, (-82, 0, 0))],
                   "Leg.BL": [(1, (78, 0, 0)), (49, (78, 0, 0))], "Leg.BR": [(1, (78, 0, 0)), (49, (78, 0, 0))],
                   "Neck": [(1, (22, 0, 0)), (49, (22, 0, 0))], "Head": [(1, (-6, 0, 0)), (25, (-4, 0, 0)), (49, (-6, 0, 0))],
                   "Ear.L": [(1, (0, -8, 0)), (49, (0, -8, 0))], "Ear.R": [(1, (0, 8, 0)), (49, (0, 8, 0))],
                   "Tail1": [(1, (55, 0, -20)), (49, (55, 0, -20))]}, 49,
      loc_keys={"Root": [(1, (0, -leg * 0.86, 0)), (25, (0, -leg * 0.84, 0)), (49, (0, -leg * 0.86, 0))]})
    # paws_up: stands on hind legs against a window sill
    A(arm, "paws_up", {"Body": [(1, (55, 0, 0)), (25, (55, 0, 0))],
                       "Leg.BL": [(1, (55, 0, 0)), (25, (55, 0, 0))], "Leg.BR": [(1, (55, 0, 0)), (25, (55, 0, 0))],
                       "Leg.FL": [(1, (20, 0, 0)), (25, (20, 0, 0))], "Leg.FR": [(1, (20, 0, 0)), (25, (20, 0, 0))],
                       "Neck": [(1, (50, 0, 0)), (25, (50, 0, 0))], "Head": [(1, (8, 0, 0)), (25, (8, 0, 0))],
                       "Tail1": [(1, (0, 0, -15)), (13, (0, 0, 15)), (25, (0, 0, -15))]}, 25)
    # head_lift: from resting chin-down to alert (puppy in the carrier)
    A(arm, "head_lift", {"Neck": [(1, (35, 0, 0)), (12, (35, 0, 0)), (24, (0, 0, 0)), (36, (0, 0, 0))],
                         "Head": [(1, (15, 0, 0)), (12, (15, 0, 0)), (24, (-4, 0, 6)), (36, (0, 0, 0))],
                         "Tail1": [(1, (0, 0, 0)), (24, (0, 0, -20)), (28, (0, 0, 20)), (32, (0, 0, -20)), (36, (0, 0, 20))]}, 36)
