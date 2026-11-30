/**
 * Word-anchored keyframes. Any keyframe time in a scene JSON track may be a string instead of a frame:
 *   "@midnight"     shot-local frame where that word (of this shot's narration) starts
 *   "@stops+2"      ...plus/minus frames
 *   "@stops.e"      ...where the word ends
 *   "end" / "end-3" last frame of the shot
 *   "50%"           fraction of the shot duration
 * Anchors are resolved against the timeline (real voice timestamps) once per shot, so re-recording
 * the voice re-times every movement without touching the scene JSON.
 */
export type TimelineWord = { shot?: number; w: string; s: number; e: number };

const norm = (t: string) => t.toLowerCase().replace(/[^a-z0-9']/g, "");

export function resolveTime(
  key: number | string, ctx: { words: TimelineWord[]; startF: number; endF: number; fps: number; shotId: string },
): number {
  if (typeof key === "number") return key;
  const dur = ctx.endF - ctx.startF + 1;
  let m = key.match(/^end([+-]\d+)?$/);
  if (m) return dur - 1 + Number(m[1] ?? 0);
  m = key.match(/^(\d+(?:\.\d+)?)%$/);
  if (m) return Math.round((Number(m[1]) / 100) * (dur - 1));
  m = key.match(/^@([^.+-]+)(\.e)?([+-]\d+)?$/);
  if (m) {
    const w = ctx.words.find((x) => norm(x.w) === norm(m![1]));
    if (!w) throw new Error(`shot ${ctx.shotId}: anchor "${key}" matches no narration word in this shot`);
    const sec = m[2] ? w.e : w.s;
    return Math.round(sec * ctx.fps) - ctx.startF + Number(m[3] ?? 0);
  }
  throw new Error(`shot ${ctx.shotId}: bad keyframe time "${key}"`);
}

/** Deep-copies a shot, replacing anchor strings in every `{k: [[time, value], ...]}` track (and reveal.start). */
export function resolveShot<T>(shot: T, ctx: Parameters<typeof resolveTime>[1]): T {
  const walk = (o: unknown): unknown => {
    if (Array.isArray(o)) return o.map(walk);
    if (o && typeof o === "object") {
      const r: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(o)) {
        if (k === "k" && Array.isArray(v)) r[k] = v.map(([t, val]: [number | string, unknown]) => [resolveTime(t, ctx), walk(val)]);
        else if ((k === "start" || k === "at") && (typeof v === "string")) r[k] = resolveTime(v, ctx);
        else r[k] = walk(v);
      }
      return r;
    }
    return o;
  };
  return walk(shot) as T;
}
