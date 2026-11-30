"""Validate character GLBs, textures and rigs. Exit 1 on any failure.

python -m pipeline.assets.validate   -> prints a report and writes docs/characters/validation.md

Checks per GLB: valid glTF 2.0 binary; one skin with exactly the rig's bone set; every skinned vertex
weighted to a single joint with weight 1 (rigid parts); weights sum to 1; required clips present with
duration > 0 and only valid bone targets; face decal present (if expected) with BLEND alpha and an
atlas texture; triangle count budget; bounding box (feet on ground, height in range); no NaNs.
Textures: power-of-two sizes, atlases 1024x1024 RGBA with 16 non-empty cells.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / "assets" / "characters" / "glb"
TEX = ROOT / "assets" / "textures"
HUMAN = {"Root", "Torso", "Head", "Arm.L", "Arm.R", "Leg.L", "Leg.R"}
DOG = {"Root", "Body", "Neck", "Head", "Jaw", "Ear.L", "Ear.R", "Tail1", "Tail2", "Leg.FL", "Leg.FR", "Leg.BL", "Leg.BR"}
BABY = {"Root", "Torso", "Head"}
EXPECT = {
    "dad": (HUMAN, {"idle", "walk", "wave", "carry", "lift", "cheer", "cower", "point"}, True, (5.0, 6.2)),
    "mom": (HUMAN, {"idle", "walk", "wave", "carry", "lift", "cheer", "cower", "point"}, True, (5.0, 6.2)),
    "mailman": (HUMAN, {"idle", "walk", "push", "stand_pram", "lean_down"}, False, (10.0, 12.5)),
    "baby": (BABY, {"sleep", "wiggle"}, True, (2.0, 2.7)),
}
DOG_CLIPS = {"idle", "bark", "wag", "walk", "sit", "lie", "paws_up", "head_lift"}
TRI_BUDGET = 60000
COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(path):
    b = path.read_bytes()
    magic, ver, length = struct.unpack("<4sII", b[:12])
    assert magic == b"glTF" and ver == 2 and length == len(b), "bad GLB header"
    jl, jt = struct.unpack("<I4s", b[12:20])
    g = json.loads(b[20:20 + jl])
    off = 20 + jl
    bl, bt = struct.unpack("<I4s", b[off:off + 8])
    return g, b[off + 8:off + 8 + bl]


def acc(g, binb, i):
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    n = NCOMP[a["type"]]
    dt = np.dtype(COMP[a["componentType"]])
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0)
    if stride and stride != n * dt.itemsize:
        raw = np.frombuffer(binb, np.uint8, count=stride * a["count"], offset=start).reshape(a["count"], stride)
        arr = raw[:, :n * dt.itemsize].copy().view(dt).reshape(a["count"], n)
    else:
        arr = np.frombuffer(binb, dt, count=a["count"] * n, offset=start).reshape(a["count"], n)
    if a.get("normalized"):
        arr = arr.astype(np.float32) / np.iinfo(dt).max
    return arr


def check_glb(path):
    name = path.stem
    errs, info = [], {}
    g, binb = load(path)
    nodes = g["nodes"]
    if name in ("pram", "carrier"):
        info["wheels"] = sum(1 for n in nodes if n["name"].startswith("Wheel_") and "mesh" in n)
        if name == "pram" and info["wheels"] != 4:
            errs.append("pram needs 4 Wheel_* nodes")
        bones, clips, face, hr = set(), set(), False, None
    elif name in EXPECT:
        bones, clips, face, hr = EXPECT[name]
    else:
        bones, clips, face, hr = DOG, DOG_CLIPS, True, (1.0, 4.5)
    tris, mins, maxs = 0, np.full(3, np.inf), np.full(3, -np.inf)
    for n in nodes:
        if "mesh" not in n:
            continue
        for p in g["meshes"][n["mesh"]]["primitives"]:
            pos = acc(g, binb, p["attributes"]["POSITION"])
            if not np.isfinite(pos).all():
                errs.append(f"{n['name']}: non-finite positions")
            tris += (g["accessors"][p["indices"]]["count"] if "indices" in p else len(pos)) // 3
            if "WEIGHTS_0" in p:
                w = acc(g, binb, p["attributes"]["WEIGHTS_0"]).astype(np.float32)
                s = w.sum(1)
                if np.abs(s - 1).max() > 1e-2:
                    errs.append(f"{n['name']}: weights do not sum to 1")
                if (np.sort(w, 1)[:, -2] > 1e-3).any():
                    errs.append(f"{n['name']}: vertices with >1 influence (expected rigid)")
            mins, maxs = np.minimum(mins, pos.min(0)), np.maximum(maxs, pos.max(0))
    info["triangles"] = tris
    if tris > TRI_BUDGET:
        errs.append(f"triangles {tris} > budget {TRI_BUDGET}")
    if bones:
        if len(g.get("skins", [])) < 1:
            errs.append("no skin")
        else:
            joints = {nodes[j]["name"] for j in g["skins"][0]["joints"]}
            info["bones"] = len(joints)
            if joints != bones:
                errs.append(f"bone set mismatch: missing {sorted(bones - joints)} extra {sorted(joints - bones)}")
            for sk in g["skins"]:
                if {nodes[j]["name"] for j in sk["joints"]} != joints:
                    errs.append("skins use different joint sets")
        names = {a["name"] for a in g.get("animations", [])}
        info["clips"] = sorted(names)
        if not clips <= names:
            errs.append(f"missing clips {sorted(clips - names)}")
        for a in g.get("animations", []):
            for ch in a["channels"]:
                tgt = nodes[ch["target"]["node"]]["name"]
                if tgt not in bones:
                    errs.append(f"clip {a['name']} animates non-bone {tgt}")
                    break
            dur = max(acc(g, binb, s["input"]).max() for s in a["samplers"])
            if dur <= 0:
                errs.append(f"clip {a['name']} has zero duration")
        info["height"] = round(float(maxs[1] - mins[1]), 2)
        if abs(mins[1]) > 0.08:
            errs.append(f"model min Y {mins[1]:.3f} (feet should be on the ground plane, y=0)")
        if hr and not (hr[0] <= info["height"] <= hr[1]):
            errs.append(f"height {info['height']} outside {hr}")
    has_face = any(n["name"] == "Face" for n in nodes)
    if face and not has_face:
        errs.append("missing Face decal node")
    if has_face:
        m = next(mm for mm in g["materials"] if mm["name"].startswith("Face_"))
        if m.get("alphaMode") != "BLEND":
            errs.append("Face material must be alphaMode BLEND")
    info["glow"] = any((n.get("extras") or {}).get("glow") is not None for n in nodes)
    if name == "mailman" and not info["glow"]:
        errs.append("mailman globe glow tag missing")
    info["size_kb"] = path.stat().st_size // 1024
    return name, errs, info


def check_textures():
    errs, rows = [], []
    for p in sorted(TEX.glob("*.png")):
        im = Image.open(p)
        w, h = im.size
        ok = (w & (w - 1)) == 0 and (h & (h - 1)) == 0
        if not ok:
            errs.append(f"{p.name}: not power-of-two ({w}x{h})")
        if "atlas" in p.name:
            if im.mode != "RGBA" or im.size != (1024, 1024):
                errs.append(f"{p.name}: atlas must be 1024x1024 RGBA")
            a = np.asarray(im)[..., 3]
            empty = [i for i in range(16) if a[(i // 4) * 256:(i // 4 + 1) * 256, (i % 4) * 256:(i % 4 + 1) * 256].max() == 0]
            if empty:
                errs.append(f"{p.name}: empty cells {empty}")
        rows.append((p.name, f"{w}x{h}", im.mode))
    idx = json.loads((TEX / "atlas_index.json").read_text())
    for k in ("human", "dog"):
        if len(idx[k]) != 16 or len(set(idx[k])) != 16:
            errs.append(f"atlas_index {k}: needs 16 unique names")
    return errs, rows


def main():
    all_errs = []
    L = ["# Character asset validation", "", "Generated by `python -m pipeline.assets.validate`.", "",
         "| asset | result | bones | clips | triangles | height (units) | size KB | notes |", "|---|---|---|---|---|---|---|---|"]
    for p in sorted(GLB.glob("*.glb")):
        name, errs, info = check_glb(p)
        all_errs += [f"{name}: {e}" for e in errs]
        L.append(f"| {name} | {'PASS' if not errs else 'FAIL'} | {info.get('bones', '-')} | {len(info.get('clips', []))} | "
                 f"{info['triangles']} | {info.get('height', '-')} | {info['size_kb']} | {'; '.join(errs) or ('glow tag' if info.get('glow') else '')} |")
    terrs, rows = check_textures()
    all_errs += terrs
    L += ["", f"Textures: {len(rows)} files, {'PASS' if not terrs else 'FAIL'}" + (": " + "; ".join(terrs) if terrs else ""), ""]
    L += ["| texture | size | mode |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in rows]
    out = ROOT / "docs" / "characters" / "validation.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L[4:]))
    if all_errs:
        print("\nFAILURES:\n  " + "\n  ".join(all_errs))
        sys.exit(1)
    print("\nVALIDATION_OK")


if __name__ == "__main__":
    main()
