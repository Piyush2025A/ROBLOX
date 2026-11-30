"""Build character GLBs from JSON specs (headless Blender).

blender -b --factory-startup --python blender/scripts/build_characters.py -- [--only name,...] [--out assets/characters/glb]
Specs: assets/characters/specs/*.json (humans/creatures), assets/characters/breeds/*.json (dogs, shared rig).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "blender"))

from lib import core, dog, human, props  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets", "characters", "glb"))
    a = ap.parse_args(argv)
    only = set(filter(None, a.only.split(",")))
    jobs = []
    for kind in ("specs", "breeds"):
        d = os.path.join(ROOT, "assets", "characters", kind)
        for f in sorted(os.listdir(d)):
            spec = json.load(open(os.path.join(d, f)))
            spec["_kind"] = kind
            jobs.append(spec)
    jobs += [{"name": "pram", "_kind": "prop"}, {"name": "carrier", "_kind": "prop"}]
    for spec in jobs:
        if only and spec["name"] not in only:
            continue
        core.reset()
        if spec["_kind"] == "breeds":
            arm = dog.build_dog(spec)
            dog.actions_dog(arm, spec)
            extras = {"asset": spec["name"], "rig": "quadruped_v1", "faceAtlas": "dog"}
        elif spec["_kind"] == "prop":
            (props.build_pram if spec["name"] == "pram" else props.build_carrier)()
            extras = {"asset": spec["name"], "rig": "none"}
        elif spec["build"] == "human":
            arm = human.build_human(spec)
            human.actions_humanoid(arm, "adult")
            extras = {"asset": spec["name"], "rig": "humanoid_v1", "faceAtlas": "human"}
        elif spec["build"] == "mailman":
            arm = human.build_mailman(spec)
            human.actions_humanoid(arm, "mailman")
            extras = {"asset": spec["name"], "rig": "humanoid_v1", "faceAtlas": "none"}
        elif spec["build"] == "baby":
            arm = human.build_baby(spec)
            human.actions_baby(arm)
            extras = {"asset": spec["name"], "rig": "baby_v1", "faceAtlas": "human"}
        core.export_glb(os.path.join(a.out, spec["name"] + ".glb"), extras)


main()
