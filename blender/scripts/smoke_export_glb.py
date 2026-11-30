"""Headless Blender smoke test: build a blocky placeholder character, rig it, animate, export GLB.

Usage:
    blender --background --factory-startup --python blender/scripts/smoke_export_glb.py -- --out public/smoke/smoke_character.glb

This is a pipeline check only (geometry + materials + armature + action + glTF export),
NOT character design.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=24)
    return ap.parse_args(argv)


def material(name, rgba):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
    return m


def box(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    return o


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = args.fps

    yellow = material("Skin", (1.0, 0.8, 0.1, 1))
    blue = material("Shirt", (0.1, 0.4, 0.9, 1))
    green = material("Pants", (0.2, 0.7, 0.2, 1))

    # (name, size, location, material, bone)
    parts = [
        ("Head", (0.8, 0.8, 0.8), (0, 0, 2.75), yellow, "torso"),
        ("Torso", (1.2, 0.6, 1.2), (0, 0, 1.75), blue, "torso"),
        ("ArmL", (0.5, 0.5, 1.2), (0.85, 0, 1.75), yellow, "arm.L"),
        ("ArmR", (0.5, 0.5, 1.2), (-0.85, 0, 1.75), yellow, "arm.R"),
        ("LegL", (0.55, 0.55, 1.15), (0.3, 0, 0.575), green, "leg.L"),
        ("LegR", (0.55, 0.55, 1.15), (-0.3, 0, 0.575), green, "leg.R"),
    ]
    meshes = [(box(n, s, l, m), b) for n, s, l, m, b in parts]

    # Armature
    bpy.ops.object.armature_add(location=(0, 0, 0))
    arm = bpy.context.active_object
    arm.name = "Rig"
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    root = eb[0]
    root.name = "torso"
    root.head, root.tail = (0, 0, 1.15), (0, 0, 2.35)
    for name, head, tail in [
        ("arm.L", (0.85, 0, 2.35), (0.85, 0, 1.15)),
        ("arm.R", (-0.85, 0, 2.35), (-0.85, 0, 1.15)),
        ("leg.L", (0.3, 0, 1.15), (0.3, 0, 0.0)),
        ("leg.R", (-0.3, 0, 1.15), (-0.3, 0, 0.0)),
    ]:
        b = eb.new(name)
        b.head, b.tail, b.parent = head, tail, root
    bpy.ops.object.mode_set(mode="OBJECT")

    # Rigid skinning: each part fully weighted to one bone
    for obj, bone in meshes:
        vg = obj.vertex_groups.new(name=bone)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
        obj.parent = arm
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm

    # Walk-cycle action (1 second loop)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    arm.animation_data_create()
    action = bpy.data.actions.new("Walk")
    arm.animation_data.action = action
    swing = math.radians(35)
    for frame, s in [(1, 1), (args.fps // 2 + 1, -1), (args.fps + 1, 1)]:
        for bone, sign in [("arm.L", 1), ("arm.R", -1), ("leg.L", -1), ("leg.R", 1)]:
            pb = arm.pose.bones[bone]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (swing * s * sign, 0, 0)
            pb.keyframe_insert("rotation_euler", frame=frame)
    bpy.ops.object.mode_set(mode="OBJECT")
    scene.frame_start, scene.frame_end = 1, args.fps + 1

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_animations=True,
        export_skins=True,
        export_apply=False,
        export_yup=True,
    )
    print(f"SMOKE_GLB_OK {out} {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
