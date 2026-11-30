"""Cross-video comparison: roll up reference/analysis/*/summary.json into
docs/reference/aggregate.md (committed) + reference/analysis/aggregate.json (local)."""
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "reference" / "analysis"


def main():
    sums = [json.loads(p.read_text()) for p in sorted(A.glob("*/summary.json")) if not p.parent.name.startswith("_")]
    if not sums:
        raise SystemExit("no analyses found")
    stat = lambda k: [s[k] for s in sums if s.get(k) is not None]
    agg = {
        "videos": len(sums), "total_frames": sum(stat("frames_analyzed")),
        "native_fps": sorted(set(stat("native_fps"))), "resolutions": sorted(set(stat("resolution"))),
        "duration": {"min": min(stat("duration")), "median": float(np.median(stat("duration"))), "max": max(stat("duration"))},
    }
    for k in ["avg_shot_sec", "cuts_per_min", "first_cut_sec", "mean_luma", "mean_sat", "mean_colourfulness",
              "mean_motion", "lufs", "onsets_per_sec", "words_per_sec"]:
        v = stat(k)
        if v:
            agg[k] = {"median": round(float(np.median(v)), 2), "p25": round(float(np.percentile(v, 25)), 2),
                      "p75": round(float(np.percentile(v, 75)), 2)}
    cams = Counter()
    for s in sums:
        cams.update(s["camera_moves"])
    agg["camera_moves"] = dict(cams.most_common())
    (A / "aggregate.json").write_text(json.dumps(agg, indent=2))

    out = ROOT / "docs" / "reference" / "aggregate.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# Automated cross-video metrics ({agg['videos']} videos, {agg['total_frames']} frames)", "",
             "| id | dur s | frames | fps | shots | avg shot s | cuts/min | 1st cut s | LUFS | words/s | camera |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sums:
        cam = ", ".join(f"{k}:{v}" for k, v in s["camera_moves"].items())
        lines.append(f"| {s['id']} | {s['duration']:.1f} | {s['frames_analyzed']} | {s['native_fps']:.2f} | {s['shots']} | "
                     f"{s['avg_shot_sec']} | {s['cuts_per_min']} | {s['first_cut_sec']} | {s['lufs']} | {s['words_per_sec']} | {cam} |")
    lines += ["", "## Distribution (median [p25–p75])", ""]
    for k, v in agg.items():
        if isinstance(v, dict) and "p25" in v:
            lines.append(f"- **{k}**: {v['median']} [{v['p25']}–{v['p75']}]")
    d = agg["duration"]
    lines += [f"- **duration s**: min {d['min']:.1f} / median {d['median']:.1f} / max {d['max']:.1f}",
              f"- **native fps**: {agg['native_fps']}, **resolutions**: {agg['resolutions']}"]
    lines += [f"- **camera moves (shot count)**: {agg['camera_moves']}"]
    out.write_text("\n".join(lines) + "\n")
    print(f"AGGREGATED {agg['videos']} videos / {agg['total_frames']} frames -> {out}")


if __name__ == "__main__":
    main()
