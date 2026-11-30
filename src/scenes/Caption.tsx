import "@fontsource/fredoka/700.css";
import { AbsoluteFill } from "remotion";

/**
 * One-word burned-in caption (style bible §6): bold white rounded sans, heavy black outline + soft drop shadow,
 * horizontally centred, vertical centre ~68% of frame height. Sizes are relative to the 360x640 frame.
 */
export const WordCaption: React.FC<{ word: string | null }> = ({ word }) => {
  if (!word) return null;
  const clean = word.replace(/[.,!?…]+$/g, "");
  return (
    <AbsoluteFill style={{ alignItems: "center", pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          top: "68%",
          transform: "translateY(-50%)",
          fontFamily: "Fredoka, sans-serif",
          fontWeight: 700,
          fontSize: 31,
          lineHeight: 1,
          color: "white",
          WebkitTextStroke: "7px black",
          paintOrder: "stroke fill",
          textShadow: "2px 3px 0 rgba(0,0,0,0.55)",
          letterSpacing: 0.3,
          whiteSpace: "nowrap",
        }}
      >
        {clean}
      </div>
    </AbsoluteFill>
  );
};

/** Cinematic overlay: vignette + per-shot colour wash (cheap grade in compositing, not in WebGL). */
export const Grade: React.FC<{ vignette?: number; wash?: string }> = ({ vignette = 0.45, wash }) => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    {wash ? <AbsoluteFill style={{ background: wash, mixBlendMode: "soft-light" }} /> : null}
    <AbsoluteFill style={{ background: `radial-gradient(ellipse 75% 60% at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,${vignette}) 100%)` }} />
  </AbsoluteFill>
);
