"""Reusable environment kit for story 001 (Maple Street). Original designs, primitive-based like the reference look.

Scale: adult human ~5.5 units, door 7.6, storey 9.5. Blender Z-up, fronts face -Y (glTF/Three.js: +Z).
Objects whose name starts with "Window_" are separate glass meshes so the engine can light each window.
"""
import json
import math

import bpy
from mathutils import Vector

from . import core

M = core.material


def _join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        core.apply_transform(o)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    ob.select_set(False)
    return ob


def gable_roof(name, w, d, h, overhang, mat_roof, mat_gable, z0):
    """Ridge along X. Two sloped slabs (with thickness) + gable triangles."""
    import bmesh
    objs = []
    a = math.atan2(h, d / 2)
    drop = overhang * h / (d / 2)
    y_eave, z_eave = d / 2 + overhang, z0 - drop
    length = math.hypot(y_eave, h + drop) + 0.3
    for sd in (-1, 1):       # -1 front slope, +1 back slope
        mid = Vector((0, sd * y_eave / 2, (z_eave + z0 + h) / 2 + 0.22))
        objs.append(core.box(f"{name}_slope{sd}", (w + overhang * 2, length, 0.45), mid, mat_roof, bevel=0.08,
                             rot=(-sd * a, 0, 0), uv_density=0.25))
    objs.append(core.box(f"{name}_ridge", (w + overhang * 2, 0.7, 0.5), (0, 0, z0 + h + 0.45), mat_roof, bevel=0.15))
    for sx in (-1, 1):   # gable triangles
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ((sx * w / 2, -d / 2, z0), (sx * w / 2, d / 2, z0), (sx * w / 2, 0, z0 + h))]
        bm.faces.new(vs if sx > 0 else vs[::-1])
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.3)
        objs.append(core._finish_mesh(f"{name}_gable{sx}", bm, mat_gable, uv_density=0.25))
    return objs


def house(spec):
    """Two-storey clapboard house with porch, trim, shutters and separate window glass meshes."""
    w, d, st = spec.get("w", 22), spec.get("d", 16), spec.get("storey", 9.5)
    H = st * 2
    found = 1.2
    siding = M("Siding_" + spec["name"], tex=spec["siding"], rough=0.8)
    trim = M("Trim", tex="env_trim_white.png", rough=0.7)
    roof = M("Roof_" + spec["name"], tex=spec["roof"], rough=0.9)
    conc = M("Concrete", tex="env_concrete.png", rough=0.95)
    door_m = M("Door_" + spec["name"], color=tuple(spec["door"]), rough=0.5)
    shutter_m = M("Shutter_" + spec["name"], color=tuple(spec["shutter"]), rough=0.6)
    brick = M("Brick", tex="env_siding_brick_red.png", rough=0.9)
    brass = M("Brass", color=(0.78, 0.6, 0.28), metal=0.9, rough=0.35)
    glass = M("WindowGlass", color=(0.1, 0.13, 0.18), rough=0.15, metal=0.2, emission=(1.0, 0.78, 0.45), emit=0.0)
    parts = [core.box("foundation", (w + 0.6, d + 0.6, found), (0, 0, found / 2), conc, bevel=0.05, uv_density=0.25),
             core.box("walls", (w, d, H), (0, 0, found + H / 2), siding, bevel=0.06, uv_density=0.2)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(core.box(f"corner{sx}{sy}", (0.6, 0.6, H), (sx * w / 2, sy * d / 2, found + H / 2), trim, bevel=0.05))
    parts.append(core.box("band", (w + 0.3, d + 0.3, 0.5), (0, 0, found + st), trim, bevel=0.05))
    parts.append(core.box("eave", (w + 0.5, d + 0.5, 0.6), (0, 0, found + H + 0.1), trim, bevel=0.05))
    parts += gable_roof("roof", w, d, 7.5, 1.4, roof, siding, found + H + 0.3)
    parts.append(core.box("chimney", (2.2, 2.2, 7), (w * 0.3, d * 0.15, found + H + 5), brick, bevel=0.05, uv_density=0.4))
    parts.append(core.box("chimney_cap", (2.6, 2.6, 0.4), (w * 0.3, d * 0.15, found + H + 8.6), conc, bevel=0.05))
    windows = []
    fy = -d / 2

    def window(x, z, ww=3.6, wh=5.0, idx=0):
        for sx in (-1, 1):   # frame = 4 bars around the pane (a solid box would hide the glass)
            parts.append(core.box(f"wframe_v{idx}{sx}", (0.45, 0.5, wh + 0.9), (x + sx * (ww / 2 + 0.2), fy - 0.12, z), trim, bevel=0.05))
        for sz in (-1, 1):
            parts.append(core.box(f"wframe_h{idx}{sz}", (ww + 0.9, 0.5, 0.45), (x, fy - 0.12, z + sz * (wh / 2 + 0.2)), trim, bevel=0.05))
        parts.append(core.box(f"wsill{idx}", (ww + 1.4, 0.9, 0.35), (x, fy - 0.35, z - wh / 2 - 0.45), trim, bevel=0.06))
        parts.append(core.box(f"wmullion_v{idx}", (0.18, 0.2, wh), (x, fy - 0.16, z), trim, bevel=0.02))
        parts.append(core.box(f"wmullion_h{idx}", (ww, 0.2, 0.18), (x, fy - 0.16, z), trim, bevel=0.02))
        for sd in (-1, 1):
            parts.append(core.box(f"shutter{idx}{sd}", (1.5, 0.3, wh + 0.4), (x + sd * (ww / 2 + 1.25), fy - 0.12, z), shutter_m, bevel=0.06))
        g = core.box(f"Window_{idx}", (ww, 0.1, wh), (x, fy - 0.06, z), glass, bevel=0.0)
        g["window"] = idx
        windows.append(g)

    gz, uz = found + st * 0.55, found + st * 1.5
    window(-w * 0.3, gz, idx=0)
    window(w * 0.3, gz, idx=1)
    for i, x in enumerate((-w * 0.33, 0.0, w * 0.33)):
        window(x, uz, idx=2 + i)
    # door + porch
    parts.append(core.box("door_frame", (4.6, 0.5, 8.4), (0, fy - 0.05, found + 4.1), trim, bevel=0.06))
    parts.append(core.box("door", (3.6, 0.3, 7.6), (0, fy - 0.25, found + 3.8), door_m, bevel=0.05))
    for k in range(2):
        parts.append(core.box(f"door_panel{k}", (2.6, 0.12, 2.6), (0, fy - 0.42, found + 2.0 + k * 3.4), door_m, bevel=0.04))
    parts.append(core.sphere("knob", 0.22, (1.2, fy - 0.5, found + 3.7), brass))
    if spec.get("porch", True):
        pd = 6.5
        parts.append(core.box("porch_floor", (w * 0.62, pd, 0.6), (0, fy - pd / 2, found - 0.2), M("PorchWood", tex="env_floor_wood.png", rough=0.8), bevel=0.05, uv_density=0.3))
        for i, x in enumerate((-w * 0.29, w * 0.29)):
            parts.append(core.box(f"post{i}", (0.7, 0.7, st - 1.5), (x, fy - pd + 0.5, found + (st - 1.5) / 2), trim, bevel=0.08))
        parts.append(core.box("porch_roof", (w * 0.66, pd + 0.6, 0.5), (0, fy - pd / 2, found + st - 1.2), roof, bevel=0.06, rot=(-0.18, 0, 0), uv_density=0.25))
        parts.append(core.box("porch_rail", (w * 0.62, 0.3, 0.3), (0, fy - pd + 0.5, found + 2.6), trim, bevel=0.04))
        for k in range(3):
            parts.append(core.box(f"step{k}", (5, 1.1, 0.4), (0, fy - pd - 0.5 - k * 1.0, found - 0.6 - k * 0.4), conc, bevel=0.04))
    body = _join(parts, "House")
    for g in windows:
        core.apply_transform(g)
        g.parent = body
    body["env"] = "house_v1"
    body["windows"] = len(windows)
    return body


def street_lamp(lit=False):
    iron = M("Iron", color=(0.08, 0.09, 0.1), metal=0.7, rough=0.45)
    glass = M("LampGlass_" + ("on" if lit else "off"), color=(0.85, 0.85, 0.75) if lit else (0.25, 0.27, 0.3), rough=0.2,
              emission=(1.0, 0.85, 0.55), emit=4.0 if lit else 0.0)
    p = [core.cylinder("base", 0.7, 1.2, (0, 0, 0.6), iron, verts=16, r2=0.45),
         core.cylinder("pole", 0.22, 13, (0, 0, 7.6), iron, verts=12),
         core.box("arm", (0.25, 2.4, 0.25), (0, -1.1, 13.6), iron, bevel=0.05),
         core.cylinder("cap", 1.0, 0.5, (0, -2.2, 13.9), iron, verts=16, r2=0.2),
         core.box("head", (1.3, 1.3, 1.6), (0, -2.2, 12.9), glass, bevel=0.15)]
    return _join(p, "StreetLamp")


def picket_fence(length=8.0):
    white = M("Picket", tex="env_trim_white.png", rough=0.7)
    p = []
    for z in (1.2, 3.0):
        p.append(core.box(f"rail{z}", (length, 0.25, 0.35), (0, 0.15, z), white, bevel=0.04))
    n = int(length / 0.9)
    for i in range(n):
        x = -length / 2 + 0.45 + i * (length / n)
        p.append(core.box(f"picket{i}", (0.55, 0.18, 3.6), (x, 0, 1.8), white, bevel=0.05))
        p.append(core.ear_pyramid(f"tip{i}", 0.55, 0.18, 0.45, white, (x, 0, 3.6)))
    for x in (-length / 2, length / 2):
        p.append(core.box(f"post{x}", (0.6, 0.6, 4.4), (x, 0.1, 2.2), white, bevel=0.06))
    return _join(p, "PicketFence")


def mailbox():
    p = [core.box("post", (0.5, 0.5, 3.6), (0, 0, 1.8), M("PostWood", tex="env_wood_panel.png", rough=0.8), bevel=0.05),
         core.box("box", (1.2, 2.2, 1.2), (0, 0, 4.1), M("MailboxRed", color=(0.7, 0.12, 0.1), metal=0.3, rough=0.4), bevel=0.4, segments=4),
         core.box("flag", (0.1, 0.6, 0.9), (0.66, 0.4, 4.4), M("FlagYellow", color=(0.95, 0.75, 0.15), rough=0.5), bevel=0.02)]
    return _join(p, "Mailbox")


def maple(seed=0, leaves="env_leaves_autumn.png", height=16.0):
    import random
    r = random.Random(seed)
    bk = M("Bark", tex="env_bark.png", rough=0.95)
    lf = M("Leaves_" + leaves, tex=leaves, rough=0.9)
    p = [core.cylinder("trunk", 0.9, height * 0.55, (0, 0, height * 0.275), bk, verts=14, r2=0.6)]
    for i in range(3):
        a = i * 2.1 + r.uniform(-0.3, 0.3)
        p.append(core.box(f"branch{i}", (0.5, 0.5, 4.5), (math.cos(a) * 1.2, math.sin(a) * 1.2, height * 0.55 + 1.2), bk, bevel=0.2,
                          rot=(math.sin(a) * 0.6, -math.cos(a) * 0.6, 0)))
    for i in range(9):
        a = r.uniform(0, 2 * math.pi)
        rad = r.uniform(1.5, 4.0)
        s = r.uniform(3.8, 5.6)
        p.append(core.sphere(f"crown{i}", s, (math.cos(a) * rad, math.sin(a) * rad, height * 0.72 + r.uniform(-1.5, 3.0)), lf,
                             scale=(1, 1, 0.82), seg=16, rings=10))
    return _join(p, "Maple")


def station_wagon():
    paint = M("CarPaint", color=(0.55, 0.12, 0.1), metal=0.4, rough=0.3)
    panel = M("WoodPanel", tex="env_wood_panel.png", rough=0.6)
    chrome = M("Chrome", color=(0.8, 0.8, 0.82), metal=1.0, rough=0.2)
    glass = M("CarGlass", color=(0.12, 0.16, 0.2), metal=0.3, rough=0.1)
    tyre = M("CarTyre", color=(0.05, 0.05, 0.05), rough=0.8)
    hl = M("Headlight", color=(1, 0.97, 0.85), rough=0.2, emission=(1, 0.95, 0.8), emit=0.5)
    L, W = 17.0, 7.0
    p = [core.box("body", (W, L, 2.8), (0, 0, 2.6), paint, bevel=0.5, segments=4),
         core.box("cabin", (W - 0.6, L * 0.62, 2.8), (0, 1.6, 5.2), paint, bevel=0.5, segments=4, taper=(0.92, 0.95)),
         core.box("glass", (W - 0.4, L * 0.6, 2.0), (0, 1.6, 5.3), glass, bevel=0.3, taper=(0.92, 0.95)),
         core.box("roof", (W - 1.0, L * 0.6, 0.35), (0, 1.6, 6.65), paint, bevel=0.15),
         core.box("rack", (W - 1.6, L * 0.5, 0.2), (0, 1.6, 7.0), chrome, bevel=0.05)]
    for sx in (-1, 1):
        p.append(core.box(f"panel{sx}", (0.12, L * 0.78, 1.2), (sx * (W / 2 + 0.02), 0.4, 2.6), panel, bevel=0.05))
    for sy in (-1, 1):
        p.append(core.box(f"bumper{sy}", (W + 0.3, 0.6, 0.7), (0, sy * (L / 2 + 0.1), 1.5), chrome, bevel=0.2))
    for sx in (-1, 1):
        p.append(core.box(f"headlight{sx}", (1.4, 0.3, 0.9), (sx * 2.2, -L / 2 - 0.05, 2.9), hl, bevel=0.2))
        for sy in (-1, 1):
            p.append(core.cylinder(f"tyre{sx}{sy}", 1.35, 1.1, (sx * (W / 2 - 0.3), sy * L * 0.31, 1.35), tyre, rot=(0, math.pi / 2, 0), verts=24, bevel=0.15))
            p.append(core.cylinder(f"hub{sx}{sy}", 0.7, 1.2, (sx * (W / 2 - 0.3), sy * L * 0.31, 1.35), chrome, rot=(0, math.pi / 2, 0), verts=20))
    car = _join(p, "StationWagon")
    # rear-left door, swung open toward the camera side (+X is the car's left)
    door = _join([core.box("door", (0.35, 4.2, 4.6), (0, 2.1, 0), paint, bevel=0.2),
                  core.box("door_glass", (0.38, 3.6, 1.7), (0, 2.1, 1.3), glass, bevel=0.1)], "Door_RL")
    door.location = (W / 2, 0.8, 3.5)
    door.rotation_euler = (0, 0, math.radians(-68))
    core.apply_transform(door)
    door.parent = car
    car["env"] = "car_v1"
    car["rear_door_open"] = json.dumps([W / 2 + 1.2, 3.5, -1.0])
    return car


def wall_window():
    """Close-up wall section with a REAL window opening, deep sill, frame, glass and a dark room behind
    (for the beagle shot). Opening centre at (0, 0, 7); sill top at z=4.6; interior floor at z=0."""
    siding = M("Siding_closeup", tex="env_siding_blue.png", rough=0.8)
    trim = M("Trim", tex="env_trim_white.png", rough=0.7)
    room = M("RoomDark", tex="env_wallpaper_blue.png", rough=0.95)
    floor = M("FloorWood", tex="env_floor_wood.png", rough=0.8)
    curtain = M("Curtain", tex="env_curtain.png", rough=0.95)
    ow, oh, cz = 5.6, 5.0, 7.1
    W, Hh = 24.0, 16.0
    p = []
    # wall around the opening (4 boxes)
    p.append(core.box("wall_l", ((W - ow) / 2, 0.8, Hh), (-(ow / 2 + (W - ow) / 4), 0, Hh / 2), siding, bevel=0.02, uv_density=0.2))
    p.append(core.box("wall_r", ((W - ow) / 2, 0.8, Hh), ((ow / 2 + (W - ow) / 4), 0, Hh / 2), siding, bevel=0.02, uv_density=0.2))
    p.append(core.box("wall_b", (ow, 0.8, cz - oh / 2), (0, 0, (cz - oh / 2) / 2), siding, bevel=0.02, uv_density=0.2))
    p.append(core.box("wall_t", (ow, 0.8, Hh - cz - oh / 2), (0, 0, cz + oh / 2 + (Hh - cz - oh / 2) / 2), siding, bevel=0.02, uv_density=0.2))
    # frame (4 sides) + exterior sill + interior sill
    for sx in (-1, 1):
        p.append(core.box(f"frame_v{sx}", (0.6, 1.2, oh + 1.2), (sx * (ow / 2 + 0.3), -0.1, cz), trim, bevel=0.06))
    p.append(core.box("frame_top", (ow + 1.8, 1.2, 0.6), (0, -0.1, cz + oh / 2 + 0.3), trim, bevel=0.06))
    p.append(core.box("sill_out", (ow + 2.4, 1.6, 0.4), (0, -0.7, cz - oh / 2 - 0.2), trim, bevel=0.06))
    p.append(core.box("sill_in", (ow + 1.0, 2.4, 0.3), (0, 1.4, cz - oh / 2 - 0.15), trim, bevel=0.05))
    p.append(core.box("mullion", (0.2, 0.3, oh), (0, -0.3, cz), trim, bevel=0.02))
    # dark interior room behind
    p.append(core.box("room_back", (W, 0.4, Hh), (0, 12, Hh / 2), room, uv_density=0.2))
    p.append(core.box("room_floor", (W, 12, 0.4), (0, 6, 0), floor, uv_density=0.2))
    p.append(core.box("room_ceiling", (W, 12, 0.4), (0, 6, Hh), room, uv_density=0.2))
    for sx in (-1, 1):
        p.append(core.box(f"room_side{sx}", (0.4, 12, Hh), (sx * W / 2, 6, Hh / 2), room, uv_density=0.2))
        p.append(core.box(f"curtain{sx}", (1.6, 0.25, oh + 1.6), (sx * (ow / 2 + 0.4), 0.9, cz + 0.2), curtain, bevel=0.1, cuts=2))
    body = _join(p, "WallWindow")
    glass = M("WindowGlassClear", color=(0.6, 0.7, 0.8), rough=0.05, metal=0.1)
    g = core.box("Glass", (ow, 0.06, oh), (0, -0.25, cz), glass, bevel=0.0)
    g["glass"] = 1
    core.apply_transform(g)
    g.parent = body
    body["env"] = "wallwindow_v1"
    body["sill_top"] = cz - oh / 2
    return body


def bedroom_kid():
    """Kid's bedroom (shot 3): back wall with an OPEN window (sash raised) + blown curtains, bed with the quilt thrown back,
    nightstand + lamp, dinosaur poster, rug. Room interior spans x[-9,9], y[-8,8] (front open), z[0,11]."""
    wall = M("Wallpaper", tex="env_wallpaper_blue.png", rough=0.95)
    trim = M("Trim", tex="env_trim_white.png", rough=0.7)
    floor = M("FloorWood", tex="env_floor_wood.png", rough=0.75)
    quilt = M("QuiltStripes", tex="env_quilt_stripes.png", rough=0.95)
    sheet = M("Sheet", tex="cotton_white.png", rough=0.95)
    wood = M("FurnitureWood", tex="env_wood_panel.png", rough=0.6)
    curtain = M("CurtainKid", tex="env_curtain.png", rough=0.95)
    poster = M("PosterDino", tex="env_poster_dino.png", rough=0.8)
    rugm = M("Rug", color=(0.35, 0.45, 0.7), rough=1.0)
    lampm = M("LampShade", color=(0.95, 0.9, 0.75), rough=0.6, emission=(1, 0.85, 0.6), emit=0.0)
    W, D, H = 18.0, 16.0, 11.0
    ow, oh, cz, wx = 5.2, 5.2, 6.2, 3.6   # window opening on the back wall, offset right
    p = [core.box("floor", (W, D, 0.4), (0, 0, -0.2), floor, uv_density=0.15)]
    by = D / 2
    xl, xr = wx - ow / 2, wx + ow / 2
    p.append(core.box("back_l", (xl + W / 2, 0.6, H), ((-W / 2 + xl) / 2, by, H / 2), wall, uv_density=0.2))
    p.append(core.box("back_r", (W / 2 - xr, 0.6, H), ((xr + W / 2) / 2, by, H / 2), wall, uv_density=0.2))
    p.append(core.box("back_b", (ow, 0.6, cz - oh / 2), (wx, by, (cz - oh / 2) / 2), wall, uv_density=0.2))
    p.append(core.box("back_t", (ow, 0.6, H - cz - oh / 2), (wx, by, cz + oh / 2 + (H - cz - oh / 2) / 2), wall, uv_density=0.2))
    p.append(core.box("side_l", (0.6, D, H), (-W / 2, 0, H / 2), wall, uv_density=0.2))
    p.append(core.box("baseboard_b", (W, 0.3, 0.6), (0, by - 0.35, 0.3), trim, bevel=0.03))
    p.append(core.box("baseboard_l", (0.3, D, 0.6), (-W / 2 + 0.35, 0, 0.3), trim, bevel=0.03))
    # window frame, sill, raised sash (upper half), curtains blown inward
    for sx in (-1, 1):
        p.append(core.box(f"wf{sx}", (0.5, 0.9, oh + 0.9), (wx + sx * (ow / 2 + 0.25), by - 0.2, cz), trim, bevel=0.05))
    p.append(core.box("wf_top", (ow + 1.5, 0.9, 0.5), (wx, by - 0.2, cz + oh / 2 + 0.25), trim, bevel=0.05))
    p.append(core.box("wsill", (ow + 2.0, 1.4, 0.35), (wx, by - 0.6, cz - oh / 2 - 0.15), trim, bevel=0.05))
    p.append(core.box("sash_raised", (ow, 0.25, oh / 2), (wx, by - 0.05, cz + oh / 4), trim, bevel=0.03))
    for sx, ang in ((-1, 0.35), (1, -0.25)):
        c = core.box(f"curtain{sx}", (1.8, 0.2, oh + 2.4), (wx + sx * (ow / 2 + 0.6), by - 1.0, cz + 0.3), curtain, bevel=0.08, cuts=3)
        c.rotation_euler = (-0.28, 0, ang)
        p.append(c)
    p.append(core.cylinder("rod", 0.12, ow + 4.0, (wx, by - 0.8, cz + oh / 2 + 1.1), trim, rot=(0, math.pi / 2, 0)))
    # bed against the left wall, head at the back wall
    bx, bw, bl = -4.5, 6.0, 10.5
    p.append(core.box("bed_frame", (bw + 0.4, bl + 0.4, 1.6), (bx, by - bl / 2 - 0.6, 0.9), wood, bevel=0.15))
    p.append(core.box("headboard", (bw + 0.6, 0.6, 4.5), (bx, by - 0.5, 2.6), wood, bevel=0.2))
    p.append(core.box("footboard", (bw + 0.6, 0.5, 2.6), (bx, by - bl - 0.8, 1.6), wood, bevel=0.2))
    p.append(core.box("mattress", (bw, bl, 1.2), (bx, by - bl / 2 - 0.6, 2.2), sheet, bevel=0.3, segments=3))
    p.append(core.box("pillow", (bw * 0.75, 1.8, 0.8), (bx, by - 1.8, 3.1), sheet, bevel=0.35, segments=3, rot=(0.15, 0, 0.05)))
    # quilt thrown back: folded mass at the foot + a corner flung over the side, sheet dented where the child was
    p.append(core.box("quilt_fold", (bw + 0.4, 3.8, 1.0), (bx, by - bl + 1.6, 3.1), quilt, bevel=0.35, segments=3, rot=(0.05, 0, 0.08)))
    p.append(core.box("quilt_drape", (0.5, 3.6, 2.6), (bx + bw / 2 + 0.3, by - bl + 1.8, 2.2), quilt, bevel=0.2, rot=(0, 0.15, 0)))
    p.append(core.box("dent", (2.2, 4.5, 0.12), (bx + 0.2, by - 4.8, 2.83), M("SheetShadow", color=(0.82, 0.83, 0.86), rough=1.0), bevel=0.05))
    # nightstand + lamp, rug, poster, toy blocks
    p.append(core.box("nightstand", (2.6, 2.4, 3.0), (bx + bw / 2 + 2.0, by - 1.6, 1.5), wood, bevel=0.15))
    p.append(core.cylinder("lamp_base", 0.4, 1.4, (bx + bw / 2 + 2.0, by - 1.6, 3.7), M("LampBase", color=(0.3, 0.55, 0.7), rough=0.4), verts=14))
    p.append(core.cylinder("lamp_shade", 0.9, 1.2, (bx + bw / 2 + 2.0, by - 1.6, 4.9), lampm, verts=18, r2=0.6))
    p.append(core.box("rug", (7.0, 5.0, 0.08), (1.5, -2.0, 0.04), rugm, bevel=0.03))
    p.append(core.box("poster", (3.4, 0.08, 3.4), (-W / 2 + 0.36, -1.0, 6.8), poster, rot=(0, 0, math.pi / 2)))
    for i, (x, y, c) in enumerate([(3.0, -3.5, (0.9, 0.3, 0.3)), (3.9, -3.2, (0.3, 0.6, 0.9)), (3.4, -2.7, (0.95, 0.8, 0.2))]):
        p.append(core.box(f"block{i}", (0.8, 0.8, 0.8), (x, y, 0.4 + (0.8 if i == 2 else 0)), M(f"Block{i}", color=c, rough=0.5), bevel=0.08))
    # --- lived-in details (style bible: reference sets are dense with props)
    books = [(0.85, 0.25, 0.2), (0.2, 0.45, 0.8), (0.95, 0.75, 0.2), (0.3, 0.65, 0.35), (0.6, 0.3, 0.7), (0.95, 0.5, 0.2)]
    shx, shy = -W / 2 + 1.2, -5.2                      # bookshelf against the left wall, toward the front
    p.append(core.box("shelf_body", (1.8, 4.2, 7.0), (shx, shy, 3.5), wood, bevel=0.1))
    for k in range(4):
        p.append(core.box(f"shelf{k}", (1.6, 4.0, 0.2), (shx + 0.1, shy, 0.4 + k * 1.75), wood, bevel=0.04))
        x = shy - 1.7
        for b in range(7):
            bw_ = 0.3 + (b * 7 + k) % 3 * 0.12
            bh = 1.0 + ((b * 5 + k * 3) % 4) * 0.12
            p.append(core.box(f"book{k}{b}", (1.1, bw_, bh), (shx + 0.25, x + bw_ / 2, 0.5 + k * 1.75 + bh / 2), M(f"Book{(b + k) % 6}", color=books[(b + k) % 6], rough=0.6), bevel=0.03))
            x += bw_ + 0.04
    # desk + chair under the poster wall side, toy chest at the foot of the bed
    p.append(core.box("desk_top", (5.0, 2.6, 0.3), (5.6, -6.0, 3.6), wood, bevel=0.06))
    for lx, ly in ((3.4, -7.1), (7.8, -7.1), (3.4, -4.9), (7.8, -4.9)):
        p.append(core.box(f"desk_leg{lx}{ly}", (0.3, 0.3, 3.5), (lx, ly, 1.75), wood, bevel=0.04))
    p.append(core.box("chair_seat", (2.0, 2.0, 0.3), (5.6, -3.6, 2.2), M("ChairRed", color=(0.8, 0.25, 0.2), rough=0.5), bevel=0.08))
    p.append(core.box("chair_back", (2.0, 0.3, 2.4), (5.6, -2.75, 3.5), M("ChairRed", color=(0.8, 0.25, 0.2), rough=0.5), bevel=0.08))
    for lx, ly in ((4.8, -4.4), (6.4, -4.4), (4.8, -2.8), (6.4, -2.8)):
        p.append(core.box(f"chair_leg{lx}{ly}", (0.22, 0.22, 2.1), (lx, ly, 1.05), wood, bevel=0.03))
    p.append(core.box("desk_lamp", (0.5, 0.5, 1.4), (7.4, -6.4, 4.45), M("DeskLamp", color=(0.95, 0.8, 0.2), rough=0.4), bevel=0.15))
    p.append(core.box("notebook", (1.4, 1.0, 0.12), (5.0, -6.0, 3.8), M("Notebook", color=(0.3, 0.55, 0.85), rough=0.7), bevel=0.03, rot=(0, 0, 0.2)))
    p.append(core.box("toy_chest", (4.2, 2.4, 2.4), (bx, by - bl - 2.6, 1.2), M("ToyChest", color=(0.25, 0.55, 0.75), rough=0.6), bevel=0.2))
    p.append(core.box("toy_chest_lid", (4.4, 2.6, 0.35), (bx, by - bl - 2.6, 2.55), wood, bevel=0.1))
    # wall shelf with a toy rocket and a dino above the bed, framed family photo
    p.append(core.box("wall_shelf", (5.0, 1.2, 0.25), (bx, by - 0.9, 7.6), wood, bevel=0.04))
    p.append(core.cylinder("rocket", 0.35, 1.6, (bx - 1.3, by - 0.9, 8.55), M("RocketWhite", color=(0.95, 0.95, 0.95), rough=0.4), verts=14, r2=0.1))
    p.append(core.box("rocket_fin", (1.0, 0.15, 0.5), (bx - 1.3, by - 0.9, 7.95), M("RocketRed", color=(0.9, 0.2, 0.2), rough=0.4), bevel=0.04))
    p.append(core.box("dino_toy", (1.4, 0.6, 1.0), (bx + 1.2, by - 0.9, 8.25), M("DinoGreen", color=(0.25, 0.65, 0.4), rough=0.6), bevel=0.25))
    p.append(core.box("photo_frame", (2.0, 0.12, 1.6), (-0.6, by - 0.35, 7.4), wood, bevel=0.05))
    p.append(core.box("photo", (1.6, 0.14, 1.2), (-0.6, by - 0.36, 7.4), M("Photo", color=(0.85, 0.75, 0.55), rough=0.5), bevel=0.01))
    # plush bear slumped by the nightstand + a pennant on the side wall
    bear = M("Plush", color=(0.62, 0.42, 0.25), rough=0.95)
    p.append(core.sphere("bear_body", 0.75, (bx + bw / 2 + 2.2, by - 4.2, 0.75), bear, scale=(1, 0.9, 1.05)))
    p.append(core.sphere("bear_head", 0.55, (bx + bw / 2 + 2.2, by - 4.4, 1.85), bear))
    for sx in (-1, 1):
        p.append(core.sphere(f"bear_ear{sx}", 0.2, (bx + bw / 2 + 2.2 + sx * 0.4, by - 4.4, 2.35), bear))
    p.append(core.ear_pyramid("pennant", 0.9, 0.06, 3.0, M("Pennant", color=(0.2, 0.35, 0.8), rough=0.7), (-W / 2 + 0.36, 2.5, 8.2), rot=(0, math.pi / 2, math.pi / 2)))
    body = _join(p, "BedroomKid")
    body["env"] = "bedroom_kid_v1"
    body["window_centre"] = json.dumps([wx, cz, -by])      # Three.js coords
    return body
