"""Shared headless-Blender helpers: scene reset, rounded parts with world-scaled UVs,
materials (image / vertex-colour multiply / emissive / alpha decal), rigid-skin rigging,
keyframed actions and GLB export tuned for Three.js.

Conventions (all character builders follow these):
  * Blender Z-up, character faces -Y  ->  glTF/Three.js Y-up, facing +Z.
  * 1 unit = 1 "stud-like" unit; adult human ~5.2 units tall, origin at the feet.
  * Each rigid part is weighted 100% to one bone; parts are joined into one skinned mesh per
    character ("Body") except decals/glows that need runtime control ("Face", "*_Glow").
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

TEX_DIR = os.environ.get("ROBLOX_TEX_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "assets", "textures"))


# ---------------------------------------------------------------- scene

def reset(fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps
    sc.unit_settings.system = "NONE"
    return sc


# ---------------------------------------------------------------- materials

def _bsdf(m):
    m.use_nodes = True
    nt = m.node_tree
    return nt, nt.nodes["Principled BSDF"]


def image(name):
    path = os.path.abspath(os.path.join(TEX_DIR, name))
    return bpy.data.images.load(path, check_existing=True)


def material(name, color=(0.8, 0.8, 0.8), tex=None, rough=0.85, metal=0.0, vcol=False,
             emission=None, emit=0.0, alpha_tex=False, double=False):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, b = _bsdf(m)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Base Color"].default_value = (*color, 1.0)
    src = None
    if tex:
        it = nt.nodes.new("ShaderNodeTexImage")
        it.image = image(tex)
        if alpha_tex:
            it.image.alpha_mode = "STRAIGHT"
        src = it.outputs["Color"]
        if alpha_tex:
            nt.links.new(it.outputs["Alpha"], b.inputs["Alpha"])
    if vcol:
        ca = nt.nodes.new("ShaderNodeVertexColor")
        ca.layer_name = "Col"
        if src is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            nt.links.new(src, mix.inputs[6])
            nt.links.new(ca.outputs["Color"], mix.inputs[7])
            src = mix.outputs[2]
        else:
            src = ca.outputs["Color"]
    if src is not None:
        nt.links.new(src, b.inputs["Base Color"])
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = emit
        if tex and not vcol:
            nt.links.new(nt.nodes["Image Texture"].outputs["Color"], b.inputs["Emission Color"])
    if alpha_tex:
        m.surface_render_method = "BLENDED"
    m.use_backface_culling = not double
    return m


# ---------------------------------------------------------------- geometry

def _world_uv(bm, density):
    """Box-projected UVs scaled by world size so fabric patterns keep one density everywhere."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 0:
                u, v = co.y * (1 if n.x > 0 else -1), co.z
            elif ax == 1:
                u, v = co.x * (-1 if n.y > 0 else 1), co.z
            else:
                u, v = co.x, co.y * (1 if n.z > 0 else -1)
            l[uv].uv = (u * density, v * density)


def box(name, size, loc=(0, 0, 0), mat=None, bevel=0.1, segments=3, cuts=0, rot=(0, 0, 0), uv_density=0.5,
        taper=None, ytaper=None):
    """Rounded box. `taper` = (top_scale_x, top_scale_y) narrows the +Z end (for limbs/torsos)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    if taper:
        hz = size[2] / 2
        for v in bm.verts:
            t = (v.co.z + hz) / size[2]
            v.co.x *= 1 + (taper[0] - 1) * t
            v.co.y *= 1 + (taper[1] - 1) * t
    if ytaper:   # scale X/Z at the +Y end (e.g. dog hips narrower than chest)
        hy = size[1] / 2
        for v in bm.verts:
            t = (v.co.y + hy) / size[1]
            v.co.x *= 1 + (ytaper[0] - 1) * t
            v.co.z *= 1 + (ytaper[1] - 1) * t
    if bevel > 0:
        bevel = min(bevel, min(size) * 0.45)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, affect="EDGES", profile=0.5,
                        clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _world_uv(bm, uv_density)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if mat:
        me.materials.append(mat)
    _autosmooth(ob)
    return ob


def cylinder(name, r, depth, loc=(0, 0, 0), mat=None, verts=20, rot=(0, 0, 0), bevel=0.0, uv_density=0.5, r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if bevel:
        caps = [e for e in bm.edges if all(abs(abs(v.co.z) - depth / 2) < 1e-5 for v in e.verts)]
        rim = [e for e in caps if not all(abs(v.co.xy.length) < 1e-5 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _world_uv(bm, uv_density)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    _autosmooth(ob)
    return ob


def sphere(name, r, loc=(0, 0, 0), mat=None, scale=(1, 1, 1), seg=24, rings=16, uv_density=0.5):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r, calc_uvs=True)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if mat:
        me.materials.append(mat)
    return ob


def torus(name, R, r, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), major=32, minor=10, arc=1.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    n_major = max(3, int(major * arc))
    for i in range(n_major + (0 if arc >= 1 else 1)):
        a = 2 * math.pi * arc * i / (n_major if arc >= 1 else n_major)
        ring = []
        for j in range(minor):
            b = 2 * math.pi * j / minor
            p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    cnt = len(rings) if arc >= 1 else len(rings) - 1
    for i in range(cnt):
        a, b2 = rings[i], rings[(i + 1) % len(rings)]
        for j in range(minor):
            bm.faces.new((a[j], a[(j + 1) % minor], b2[(j + 1) % minor], b2[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _world_uv(bm, 1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    return ob


def plane(name, w, h, loc, mat=None, rot=(math.pi / 2, 0, 0)):
    """Decal plane (faces -Y by default) with 0..1 UVs."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new()
    vs = [bm.verts.new((x * w / 2, y * h / 2, 0)) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    f = bm.faces.new(vs)
    for l, (u, v) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        l[uv].uv = (u, v)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    return ob


def _autosmooth(ob, angle=40):
    # Blender 4.1+: smooth-by-angle so bevels shade softly while flat faces stay crisp
    ob.data.set_sharp_from_angle(angle=math.radians(angle))


def apply_transform(ob):
    me = ob.data
    me.transform(ob.matrix_basis)
    ob.matrix_basis = Matrix.Identity(4)


def paint(ob, fn):
    """Face-corner colour attribute 'Col' computed per face from fn(face_centre_world, normal_world) -> rgb."""
    me = ob.data
    if "Col" not in me.color_attributes:
        me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    attr = me.color_attributes["Col"]
    mw = ob.matrix_basis  # matrix_world is stale until a depsgraph update; parts are unparented here
    nm = mw.to_3x3()
    for p in me.polygons:
        c = mw @ p.center
        n = (nm @ p.normal).normalized()
        rgb = fn(c, n)
        for li in p.loop_indices:
            attr.data[li].color = (*[x ** 2.2 for x in rgb], 1.0)  # sRGB -> linear for byte storage
    return ob


# ---------------------------------------------------------------- rigging

def armature(name, bones):
    """bones: list of (name, head, tail, parent). Returns armature object (rest pose)."""
    ad = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones
    for bn, h, t, parent in bones:
        b = eb.new(bn)
        b.head, b.tail = Vector(h), Vector(t)
        b.roll = 0.0
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def bind(parts_by_bone, arm, mesh_name="CharacterMesh"):
    """Weight every part 100% to its bone, join into one skinned mesh."""
    objs = []
    for bone, parts in parts_by_bone.items():
        for p in parts:
            apply_transform(p)
            vg = p.vertex_groups.new(name=bone)
            vg.add([v.index for v in p.data.vertices], 1.0, "REPLACE")
            objs.append(p)
    if not objs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = mesh_name
    body.data.name = mesh_name
    body.parent = arm
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    body.select_set(False)
    return body


def attach(ob, arm, bone):
    """Keep a separate object (decal, glow) that follows a bone: rigid-skinned to that bone
    (more robust through glTF export than bone-parenting), keeping its own node name."""
    apply_transform(ob)
    vg = ob.vertex_groups.new(name=bone)
    vg.add([v.index for v in ob.data.vertices], 1.0, "REPLACE")
    ob.parent = arm
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    return ob


# ---------------------------------------------------------------- animation

def action(arm, name, keys, frame_end, loc_keys=None):
    """keys: {bone: [(frame, (rx, ry, rz) degrees), ...]}; loc_keys: {bone: [(frame, (x,y,z))]}.
    Rotations are in bone-local space (XYZ euler) so actions transfer across body proportions."""
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    for bone, ks in keys.items():
        pb = arm.pose.bones[bone]
        for f, r in ks:
            pb.rotation_euler = [math.radians(a) for a in r]
            pb.keyframe_insert("rotation_euler", frame=f)
    for bone, ks in (loc_keys or {}).items():
        pb = arm.pose.bones[bone]
        for f, l in ks:
            pb.location = l
            pb.keyframe_insert("location", frame=f)
    # every action keys every bone at both ends so clips fully define the pose (no leaking)
    for pb in arm.pose.bones:
        for path in ("rotation_euler", "location"):
            for f in (1, frame_end):
                fc = act.fcurves.find(f"pose.bones[\"{pb.name}\"].{path}", index=0)
                if fc is None:
                    pb.keyframe_insert(path, frame=f)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"
    act.frame_range = (1, frame_end)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 1, act)
    arm.animation_data.action = None
    return act


def export_glb(path, extras=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if extras:
        for k, v in extras.items():
            bpy.context.scene[k] = v
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(path), export_format="GLB", export_yup=True, export_apply=True,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_skins=True, export_all_influences=False, export_def_bones=False,
        export_materials="EXPORT", export_image_format="AUTO", export_extras=True,
        export_vertex_color="MATERIAL", export_texcoords=True, export_normals=True,
        export_frame_range=False, export_optimize_animation_size=True, export_reset_pose_bones=True,
    )
    print(f"GLB_OK {path} {os.path.getsize(path)} bytes")


# ---------------------------------------------------------------- sculpted shapes (hair, ears)

def _finish_mesh(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth_angle=50, uv_density=0.8):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _world_uv(bm, uv_density)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat)
    _autosmooth(ob, smooth_angle)
    return ob


def shell(name, centre, radii, mat, power=3.2, keep=None, thickness=0.08, seg=40, rings=28):
    """Superellipsoid shell (rounded-box-like) used as a hair cap that hugs a bevelled box head.
    keep(x, y, z) -> bool decides which faces stay (in local coords relative to centre); a solidify gives
    the shell real thickness so silhouettes read as sculpted hair."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    e = 2.0 / power
    for v in bm.verts:
        n = v.co.normalized()
        v.co = Vector(tuple(math.copysign(abs(c) ** e, c) * r for c, r in zip(n, radii)))
    if keep:
        dead = [f for f in bm.faces if not keep(*f.calc_center_median())]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
    if thickness:
        res = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thickness)
    return _finish_mesh(name, bm, mat, loc=centre)


def lock(name, root, direction, length, width, depth, mat, taper=0.25, curl=(0.0, 0.0), segs=6, twist=0.0):
    """A hair lock: rounded, tapered slab bent along its length.
    root: start point; direction: unit-ish vector of the first segment; curl: (dx_per_len, dz_per_len)
    bend added along the lock; returns an object in world space."""
    bm = bmesh.new()
    d0 = Vector(direction).normalized()
    side = d0.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d0).normalized()
    rings = []
    p = Vector(root)
    d = d0.copy()
    for i in range(segs + 1):
        t = i / segs
        w = width * (1 - (1 - taper) * t ** 1.4)
        h = depth * (1 - (1 - taper) * t)
        a = twist * t
        sx = side * math.cos(a) + up * math.sin(a)
        ux = up * math.cos(a) - side * math.sin(a)
        ring = [bm.verts.new(p + sx * (w / 2) * cx + ux * (h / 2) * cy)
                for cx, cy in ((-1, -0.6), (-0.6, -1), (0.6, -1), (1, -0.6), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6))]
        rings.append(ring)
        d = (d + Vector((curl[0], 0, curl[1])) / segs * 1.0).normalized()
        p = p + d * (length / segs)
    for a, b in zip(rings, rings[1:]):
        for j in range(8):
            bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
    bm.faces.new(rings[0][::-1])
    tip = bm.verts.new(p)
    for j in range(8):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % 8], tip))
    return _finish_mesh(name, bm, mat, smooth_angle=70)


def ear_pyramid(name, base_w, base_d, height, mat, loc, rot=(0, 0, 0), tip_round=0.04):
    """Upright triangular ear (prick ears): flattened pyramid with a softened tip and inner face."""
    bm = bmesh.new()
    hw, hd = base_w / 2, base_d / 2
    b = [bm.verts.new(v) for v in ((-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0))]
    t = [bm.verts.new((-tip_round, -hd * 0.3, height)), bm.verts.new((tip_round, -hd * 0.3, height)),
         bm.verts.new((tip_round, hd * 0.3, height * 0.97)), bm.verts.new((-tip_round, hd * 0.3, height * 0.97))]
    bm.faces.new(b[::-1])
    for i in range(4):
        bm.faces.new((b[i], b[(i + 1) % 4], t[(i + 1) % 4], t[i]))
    bm.faces.new(t)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(hd * 0.4, 0.04), segments=2, affect="EDGES", clamp_overlap=True)
    return _finish_mesh(name, bm, mat, loc=loc, rot=rot, smooth_angle=35)
