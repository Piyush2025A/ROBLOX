"""Character props (non-skinned): the Mailman's vintage pram and the baby carrier.
Wheels are separate nodes named Wheel_* so the engine can spin them from the frame number.
"""
import math

from mathutils import Vector

from . import core


def build_pram():
    navy = core.material("PramNavy", tex="wool_navy.png", rough=0.45)
    cream = core.material("PramCream", color=(0.93, 0.9, 0.82), rough=0.5)
    chrome = core.material("Chrome", color=(0.75, 0.76, 0.78), metal=1.0, rough=0.25)
    tyre = core.material("Tyre", color=(0.94, 0.94, 0.92), rough=0.7)
    quilt = core.material("Quilt", tex="blanket_mint.png", rough=0.95)
    shade = core.material("PramInside", color=(0.05, 0.05, 0.08), rough=0.9)
    objs = []
    tub_c = Vector((0, 0, 2.15))
    objs.append(core.box("tub", (1.5, 2.5, 1.0), tub_c, navy, bevel=0.35, segments=4, taper=(1.06, 1.04)))
    objs.append(core.box("tub_opening", (1.3, 2.2, 0.08), tub_c + Vector((0, 0, 0.5)), shade, bevel=0.05))
    objs.append(core.box("piping", (1.62, 2.62, 0.08), tub_c + Vector((0, 0, 0.47)), cream, bevel=0.04))
    # folded hood at the back (+Y end) - a quarter shell built from a torus arc, plus side panels
    hood = core.torus("hood", 0.62, 0.72, tub_c + Vector((0, 0.75, 0.55)), navy, rot=(0, math.pi / 2, 0), major=24, minor=14, arc=0.5)
    hood.scale = (1, 1, 0.3)
    objs.append(hood)
    for i in range(3):
        objs.append(core.torus(f"hood_rib{i}", 0.68 + i * 0.02, 0.03, tub_c + Vector((0, 0.55 + i * 0.22, 0.55)), cream, rot=(0, math.pi / 2, 0), arc=0.5))
    # quilt draped over the front edge, folded back (inside is in shadow)
    objs.append(core.box("quilt", (1.45, 1.0, 0.14), tub_c + Vector((0, -0.75, 0.52)), quilt, bevel=0.06, rot=(-0.12, 0, 0)))
    objs.append(core.box("quilt_drop", (1.42, 0.12, 0.6), tub_c + Vector((0, -1.28, 0.3)), quilt, bevel=0.05))
    # chassis: C-springs + axles + handle
    for s in (-1, 1):
        for y in (-0.9, 0.9):
            objs.append(core.torus(f"spring{s}{y}", 0.32, 0.05, Vector((s * 0.7, y, 1.25)), chrome, rot=(0, math.pi / 2, 0), arc=0.75))
        objs.append(core.box(f"rail{s}", (0.08, 2.6, 0.08), Vector((s * 0.7, 0, 0.95)), chrome, bevel=0.03))
        objs.append(core.box(f"handle_rod{s}", (0.12, 0.12, 1.5), Vector((s * 0.66, 1.62, 2.72)), chrome, bevel=0.04, rot=(0.55, 0, 0)))
    objs.append(core.cylinder("handle_bar", 0.15, 1.6, Vector((0, 2.0, 3.32)), cream, rot=(0, math.pi / 2, 0), bevel=0.03))
    for y in (-0.95, 0.95):
        objs.append(core.cylinder(f"axle{y}", 0.05, 1.9, Vector((0, y, 0.7 if y > 0 else 0.6)), chrome, rot=(0, math.pi / 2, 0)))
    body = _join(objs, "Pram")
    wheels = []
    for name, (x, y, r) in {"Wheel_FL": (0.95, -0.95, 0.6), "Wheel_FR": (-0.95, -0.95, 0.6),
                            "Wheel_BL": (0.95, 0.95, 0.7), "Wheel_BR": (-0.95, 0.95, 0.7)}.items():
        w = [core.torus(name + "_tyre", r - 0.07, 0.08, Vector((0, 0, 0)), tyre, rot=(0, math.pi / 2, 0), minor=10),
             core.cylinder(name + "_hub", 0.12, 0.16, Vector((0, 0, 0)), navy, rot=(0, math.pi / 2, 0))]
        for k in range(8):
            a = k * math.pi / 8
            w.append(core.box(name + f"_spoke{k}", (0.03, (r - 0.1) * 2, 0.03), Vector((0, 0, 0)), chrome, bevel=0.0, rot=(a, 0, 0)))
        wo = _join(w, name)
        wo.location = (x, y, r)
        wo["spin_radius"] = r
        wheels.append(wo)
    for wo in wheels:
        wo.parent = body
    body["prop"] = "pram_v1"
    body["handle_height"] = 3.32
    import json as _json
    body["handle"] = _json.dumps([0.0, 3.32, -2.0])   # handle-bar centre, Three.js coords (x, y-up, z-forward)
    return body


def build_carrier():
    shell = core.material("CarrierShell", color=(0.55, 0.58, 0.62), rough=0.55)
    pad = core.material("CarrierPad", tex="cotton_white.png", rough=0.95)
    canopy = core.material("CarrierCanopy", color=(0.18, 0.55, 0.58), rough=0.8)
    objs = [core.box("base", (1.5, 2.3, 0.35), (0, 0, 0.18), shell, bevel=0.15)]
    for s in (-1, 1):
        objs.append(core.box(f"wall{s}", (0.14, 2.3, 0.85), (s * 0.7, 0, 0.6), shell, bevel=0.06))
    objs.append(core.box("wall_back", (1.5, 0.14, 0.95), (0, 1.1, 0.62), shell, bevel=0.06))
    objs.append(core.box("wall_front", (1.5, 0.14, 0.55), (0, -1.1, 0.45), shell, bevel=0.06))
    objs.append(core.box("pad", (1.28, 2.05, 0.18), (0, 0, 0.42), pad, bevel=0.08))
    objs.append(core.box("pad_back", (1.28, 0.2, 0.7), (0, 0.95, 0.75), pad, bevel=0.08, rot=(-0.25, 0, 0)))
    can = core.torus("canopy", 0.6, 0.06, (0, 1.0, 0.95), canopy, rot=(0, math.pi / 2, 0), arc=0.5, minor=8)
    objs.append(can)
    objs.append(core.box("canopy_fabric", (1.34, 0.5, 0.08), (0, 1.05, 1.53), canopy, bevel=0.03, rot=(0.45, 0, 0)))
    objs.append(core.box("canopy_back", (1.34, 0.08, 0.6), (0, 1.25, 1.2), canopy, bevel=0.03))
    objs.append(core.torus("handle", 0.6, 0.07, (0, 0.62, 0.95), shell, rot=(0, math.pi / 2, 0), arc=0.5, minor=10))
    body = _join(objs, "Carrier")
    body["prop"] = "carrier_v1"
    return body


def _join(objs, name):
    import bpy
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
