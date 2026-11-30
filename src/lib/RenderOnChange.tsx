import { useThree, type RootState } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useState } from "react";
import { continueRender, delayRender } from "remotion";

/**
 * @remotion/three only re-renders the WebGL scene when the frame changes. Content that appears
 * asynchronously (GLBs finishing loading, camera retargeting) must force a render before Remotion
 * captures the frame. Put inside <ThreeCanvas> with the values that should trigger a redraw.
 */
export const RenderOnChange: React.FC<{ deps: unknown[]; onRender?: (s: RootState) => void }> = ({ deps, onRender }) => {
  const get = useThree((s) => s.get);
  const [handle] = useState(() => delayRender("RenderOnChange"));
  useLayoutEffect(() => {
    const s = get();
    onRender?.(s);
    s.gl.render(s.scene, s.camera);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => {
    const id = requestAnimationFrame(() => continueRender(handle));
    return () => cancelAnimationFrame(id);
  }, [handle]);
  return null;
};
