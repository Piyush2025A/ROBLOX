import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";

/**
 * Loads a GLB from public/ and blocks the frame until it is ready (delayRender),
 * so every rendered frame is deterministic. Reusable for any Blender export.
 */
export const useGlb = (publicPath: string): GLTF | null => {
  const [gltf, setGltf] = useState<GLTF | null>(null);
  const [handle] = useState(() => delayRender(`Loading GLB ${publicPath}`));

  useEffect(() => {
    new GLTFLoader().load(
      staticFile(publicPath),
      (g) => {
        g.scene.traverse((o) => {
          o.castShadow = true;
          o.receiveShadow = true;
        });
        setGltf(g);
        continueRender(handle);
      },
      undefined,
      (err) => cancelRender(err),
    );
  }, [publicPath, handle]);

  return gltf;
};
