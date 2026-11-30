import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";

/**
 * Loads a GLB from public/ and blocks the frame until it is ready (delayRender),
 * so every rendered frame is deterministic. Reusable for any Blender export.
 */
const cache = new Map<string, Promise<GLTF>>();
const loaded = new Map<string, GLTF>();

/** Loads (once per page) and shares a GLB; callers clone before mutating. Cached across shot cuts. */
export const useGlb = (publicPath: string): GLTF | null => {
  const [gltf, setGltf] = useState<GLTF | null>(() => loaded.get(publicPath) ?? null);
  const [handle] = useState(() => (loaded.has(publicPath) ? null : delayRender(`Loading GLB ${publicPath}`)));

  useEffect(() => {
    if (loaded.has(publicPath)) return;
    if (!cache.has(publicPath)) {
      cache.set(publicPath, new Promise<GLTF>((res, rej) => new GLTFLoader().load(staticFile(publicPath), (g) => {
        g.scene.traverse((o) => {
          o.castShadow = true;
          o.receiveShadow = true;
        });
        loaded.set(publicPath, g);
        res(g);
      }, undefined, rej)));
    }
    cache.get(publicPath)!.then((g) => {
      setGltf(g);
      if (handle !== null) continueRender(handle);
    }, (err) => cancelRender(err));
  }, [publicPath, handle]);

  return gltf;
};
