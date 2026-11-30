"""Build a timed storyboard from stories/<id>/story.json.

Each shot is tied to a narration chunk, so timing re-flows automatically:
  * now: estimated word timing (syllable-ish length weights + punctuation pauses),
    scaled to fit `narration_end_sec`;
  * with --alignment <words.json> ([{"w","s","e"}...] from pipeline.voice): real voice timestamps.
    The file may cover only the first N words (a section recorded so far); the rest stays estimated.
Frames are computed at the mandatory fps from config/video.json (24).

Usage: python -m pipeline.story.build_storyboard stories/001-the-night-mailman [--alignment words.json]
Writes: <story>/storyboard.md, <story>/script.md, <story>/timeline.json
"""
import argparse
import json
import re
from pathlib import Path

from pipeline.video_config import FPS, HEIGHT, WIDTH

PAUSE = {".": 0.22, "?": 0.22, "!": 0.22, ",": 0.10, "…": 0.35}
HOOK_SPEEDUP = 0.88   # first sentence delivered ~12% faster


def words_of(text):
    return text.replace("…", "… ").split()


def estimate(shots, end_sec, hook_end=None):
    raw, first_sentence = [], True
    for si, sh in enumerate(shots):
        for w in words_of(sh["text"]):
            core = re.sub(r"[^A-Za-z0-9']", "", w)
            d = 0.11 + 0.052 * len(core)
            if first_sentence:
                d *= HOOK_SPEEDUP
            p = PAUSE.get(w[-1], 0.0)
            raw.append([si, w, d, p])
            if w[-1] in ".?!":
                first_sentence = False
    # first sentence: scaled to finish speaking by hook_end; the rest fills up to end_sec
    n_hook = next(i for i, r in enumerate(raw) if r[1][-1] in ".?!") + 1
    hook_total = sum(d + p for _, _, d, p in raw[:n_hook]) - raw[n_hook - 1][3]
    rest_total = sum(d + p for _, _, d, p in raw[n_hook:]) - raw[-1][3]
    k_hook = (hook_end / hook_total) if hook_end else None
    t, out = 0.0, []
    if k_hook is None:
        k = end_sec / (hook_total + raw[n_hook - 1][3] + rest_total)
        k_hook = k
    else:
        k = (end_sec - hook_end - raw[n_hook - 1][3] * k_hook) / rest_total
    for i, (si, w, d, p) in enumerate(raw):
        kk = k_hook if i < n_hook else k
        out.append({"shot": si, "w": w, "s": round(t, 3), "e": round(t + d * kk, 3)})
        t += (d + p) * kk
    return out


def from_alignment(shots, path, end_sec, hook_end=None):
    """Real voice times for the aligned words. A partial alignment (the first N words, e.g. one recorded
    section) is allowed: the remaining words keep their estimated rhythm, shifted to start after the last
    aligned word and scaled to finish at end_sec."""
    al = json.loads(Path(path).read_text())
    words = [(si, w) for si, sh in enumerate(shots) for w in words_of(sh["text"])]
    if len(al) > len(words):
        raise SystemExit(f"alignment has {len(al)} words, script has only {len(words)}")
    norm = lambda t: re.sub(r"[^a-z0-9']", "", t.lower())
    for i, ((_, w), a) in enumerate(zip(words, al)):
        if norm(w) != norm(a["w"]):
            raise SystemExit(f"alignment word {i} is {a['w']!r}, script has {w!r}")
    out = [{"shot": si, "w": w, "s": a["s"], "e": a["e"]} for (si, w), a in zip(words, al)]
    n = len(al)
    if n < len(words):
        est = estimate(shots, end_sec, hook_end)
        t0 = al[-1]["e"] + PAUSE.get(al[-1]["w"][-1], 0.05)
        k = (end_sec - t0) / (est[-1]["e"] - est[n]["s"])
        out += [{**e, "s": round(t0 + (e["s"] - est[n]["s"]) * k, 3), "e": round(t0 + (e["e"] - est[n]["s"]) * k, 3)}
                for e in est[n:]]
    return out, n


def ts(sec):
    return f"{int(sec // 60)}:{sec % 60:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story_dir")
    ap.add_argument("--alignment")
    a = ap.parse_args()
    d = Path(a.story_dir)
    story = json.loads((d / "story.json").read_text())
    shots = story["shots"]
    total_frames = round(story["target_duration_sec"] * FPS)
    n_aligned = 0
    if a.alignment:
        words, n_aligned = from_alignment(shots, a.alignment, story["narration_end_sec"], story.get("hook_end_sec"))
    else:
        words = estimate(shots, story["narration_end_sec"], story.get("hook_end_sec"))

    timeline = []
    for si, sh in enumerate(shots):
        ws = [w for w in words if w["shot"] == si]
        start_f = 0 if si == 0 else round(ws[0]["s"] * FPS)
        timeline.append({**sh, "index": si + 1, "start_f": start_f, "words": ws})
    for i, sh in enumerate(timeline):
        sh["end_f"] = (timeline[i + 1]["start_f"] - 1) if i + 1 < len(timeline) else total_frames - 1
        sh["dur"] = round((sh["end_f"] - sh["start_f"] + 1) / FPS, 3)
    (d / "timeline.json").write_text(json.dumps({"fps": FPS, "width": WIDTH, "height": HEIGHT,
                                                  "total_frames": total_frames, "words": words,
                                                  "shots": [{k: v for k, v in s.items() if k != "words"} for s in timeline]},
                                                 indent=1))

    n_words = len(words)
    durs = sorted(s["dur"] for s in timeline)
    med = durs[len(durs) // 2]
    first_cut = timeline[1]["start_f"] / FPS
    if not a.alignment:
        src = "estimated word timing (re-time from the real voice track later)"
    elif n_aligned == n_words:
        src = "voice alignment"
    else:
        src = (f"voice alignment for words 1–{n_aligned} (to {words[n_aligned - 1]['e']:.2f} s); "
               f"the rest is estimated until those sections are recorded")

    L = [f"# Storyboard: {story['title']}", "",
         f"{WIDTH}×{HEIGHT} at {FPS} fps, {total_frames} frames ({story['target_duration_sec']} s). "
         f"{n_words} words, {len(timeline)} shots, median shot {med:.2f} s, first cut at {first_cut:.2f} s. Timing source: {src}.",
         "Captions show one word at a time, timed to each spoken word (style bible §6). Every shot is a hard cut unless noted.", "",
         "| # | time | frames | narration (caption words) | shot / angle / move | location | action | expression | FX / sound |",
         "|---|---|---|---|---|---|---|---|---|"]
    for s in timeline:
        L.append(f"| {s['index']} | {ts(s['start_f'] / FPS)}–{ts((s['end_f'] + 1) / FPS)} | {s['start_f']}–{s['end_f']} | "
                 f"{s['text']} | {s['shot']} / {s['angle']} / {s['move']} | {s['loc']} | {s['action']} | {s['expr']} | {s['fx']} |")
    L += ["", "## Word timing", "", " ".join(f"`{w['w']}` {w['s']:.2f}" for w in words), ""]
    (d / "storyboard.md").write_text("\n".join(L))

    sents = " ".join(s["text"] for s in shots)
    S = [f"# {story['title']}", "", f"**Logline:** {story['logline']}", "", f"**Audience:** {story['audience']}",
         f"**Voice:** {story['voice']}", "", "## Narration (60 s)", "", sents, "",
         f"Word count: **{n_words}**. Narration runs 0.00–{words[-1]['e']:.2f} s and the video ends on the last word "
         f"(frame {total_frames - 1}).", "", "## Twist", "", story["twist"], "", "## Planted clues", ""]
    S += [f"- {c}" for c in story["clues"]]
    if story.get("continuity"):
        S += ["", "## Continuity", ""] + [f"- {c}" for c in story["continuity"]]
    S += ["", "## Characters (original)", ""] + [f"- **{k}**: {v}" for k, v in story["characters"].items()]
    S += ["", "## Locations", ""] + [f"- **{k}**: {v}" for k, v in story["locations"].items()]
    (d / "script.md").write_text("\n".join(S) + "\n")
    print(f"{story['id']}: {n_words} words, {len(timeline)} shots, median {med:.2f}s, first cut {first_cut:.2f}s, "
          f"last word ends {words[-1]['e']:.2f}s")


if __name__ == "__main__":
    main()
