/**
 * Keyframe evaluation for JSON scene instructions. A value is either a constant (number | number[] | string)
 * or a track: { "k": [[frame, value], ...], "ease": "inOut" | "linear" | "in" | "out" | "hold" }.
 * Frames are shot-local (0 = first frame of the shot). Strings always hold (step).
 */
export type Val = number | number[] | string;
export type Track<T extends Val = Val> = T | { k: [number, T][]; ease?: Ease };
export type Ease = "inOut" | "linear" | "in" | "out" | "hold";

const E: Record<Ease, (x: number) => number> = {
  linear: (x) => x,
  inOut: (x) => x * x * (3 - 2 * x),
  in: (x) => x * x,
  out: (x) => 1 - (1 - x) * (1 - x),
  hold: () => 0,
};

const isTrack = (v: unknown): v is { k: [number, Val][]; ease?: Ease } =>
  typeof v === "object" && v !== null && !Array.isArray(v) && "k" in (v as object);

export function at<T extends Val>(v: Track<T> | undefined, f: number, dflt?: T): T {
  if (v === undefined) return dflt as T;
  if (!isTrack(v)) return v as T;
  const k = v.k;
  if (f <= k[0][0]) return k[0][1] as T;
  if (f >= k[k.length - 1][0]) return k[k.length - 1][1] as T;
  let i = 0;
  while (k[i + 1][0] < f) i++;
  const [f0, a] = k[i];
  const [f1, b] = k[i + 1];
  if (typeof a === "string" || typeof b === "string") return a as T;
  const x = E[v.ease ?? "inOut"]((f - f0) / (f1 - f0));
  if (typeof a === "number") return (a + ((b as number) - a) * x) as T;
  return (a as number[]).map((av, j) => av + ((b as number[])[j] - av) * x) as T;
}

/** deterministic smooth noise in [-1, 1] (for camera shake / tremble) */
export const noise1 = (t: number, seed = 0) => {
  const h = (n: number) => {
    const s = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  const i = Math.floor(t);
  const fr = t - i;
  const u = fr * fr * (3 - 2 * fr);
  return h(i) * (1 - u) + h(i + 1) * u;
};
