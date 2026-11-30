"""Build environment GLBs (headless Blender): blender -b --factory-startup --python blender/scripts/build_environments.py -- [--only a,b]"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "blender"))
from lib import core, env  # noqa: E402

HOUSES = {
    "house_blue": dict(siding="env_siding_blue.png", roof="env_roof_grey.png", door=(0.62, 0.12, 0.12), shutter=(0.16, 0.22, 0.32)),
    "house_cream": dict(siding="env_siding_cream.png", roof="env_roof_brown.png", door=(0.16, 0.3, 0.22), shutter=(0.2, 0.36, 0.26)),
    "house_sage": dict(siding="env_siding_sage.png", roof="env_roof_grey.png", door=(0.9, 0.78, 0.3), shutter=(0.95, 0.95, 0.92)),
    "house_red": dict(siding="env_siding_brick_red.png", roof="env_roof_grey.png", door=(0.15, 0.2, 0.35), shutter=(0.15, 0.15, 0.17)),
}
JOBS = {**{k: (lambda k=k: env.house(dict(HOUSES[k], name=k))) for k in HOUSES},
        "street_lamp_off": lambda: env.street_lamp(False),
        "street_lamp_on": lambda: env.street_lamp(True),
        "picket_fence": env.picket_fence,
        "mailbox": env.mailbox,
        "maple_autumn": lambda: env.maple(1, "env_leaves_autumn.png"),
        "maple_green": lambda: env.maple(2, "env_leaves_green.png", 18.0),
        "station_wagon": env.station_wagon,
        "wall_window": env.wall_window,
        "bedroom_kid": env.bedroom_kid}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--only", default="")
ap.add_argument("--out", default=os.path.join(ROOT, "assets", "environments", "glb"))
a = ap.parse_args(argv)
only = set(filter(None, a.only.split(",")))
for name, fn in JOBS.items():
    if only and name not in only:
        continue
    core.reset()
    fn()
    core.export_glb(os.path.join(a.out, name + ".glb"), {"asset": name})
