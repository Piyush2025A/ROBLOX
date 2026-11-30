"""Inspect a GLB's JSON chunk (no deps): meshes, skins, animations. Used to verify Blender exports."""
import json
import struct
import sys


def inspect(path: str) -> dict:
    with open(path, "rb") as f:
        magic, _version, _length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", "not a GLB file"
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        assert chunk_type == b"JSON"
        gltf = json.loads(f.read(chunk_len))
    return {
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "skins": len(gltf.get("skins", [])),
        "joints": sum(len(s["joints"]) for s in gltf.get("skins", [])),
        "animations": [a.get("name") for a in gltf.get("animations", [])],
    }


if __name__ == "__main__":
    info = inspect(sys.argv[1])
    print("  GLB:", info)
    if "--require-rig" in sys.argv:
        assert info["skins"] >= 1 and info["animations"], "GLB missing skin or animation"
