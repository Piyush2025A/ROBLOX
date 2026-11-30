import { useFrame, useThree } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useState } from "react";
import { continueRender, delayRender, staticFile } from "remotion";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { useGlb } from "../lib/GlbModel";

// ------------------------------------------------------------------ deterministic RNG (no Math.random)
export const rng = (seed: number) => () => {
  let t = (seed += 0x6d2b79f5);
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

// ------------------------------------------------------------------ assets
export const useAssets = <K extends string>(paths: Record<K, string>) => {
  const out = {} as Record<K, GLTF | null>;
  for (const k of Object.keys(paths) as K[]) {
    // eslint-disable-next-line react-hooks/rules-of-hooks
    out[k] = useGlb(paths[k]);
  }
  const ready = (Object.values(out) as (GLTF | null)[]).every(Boolean);
  return { a: out as Record<K, GLTF>, ready };
};

const texCache = new Map<string, THREE.Texture>();
/** Number of textures still loading; Renderer waits for 0 before drawing the frame Remotion captures. */
export const texLoading = { n: 0 };
export const useTex = (name: string, repeat: [number, number] = [1, 1], srgb = true) => {
  const tex = useMemo(() => {
    const key = `${name}:${repeat.join("x")}`;
    if (texCache.has(key)) return texCache.get(key)!;
    texLoading.n += 1;
    const done = () => { texLoading.n -= 1; };
    const t = new THREE.TextureLoader().load(staticFile(`tex/${name}`), done, undefined, done);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(...repeat);
    t.anisotropy = 4;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    texCache.set(key, t);
    return t;
  }, [name, repeat[0], repeat[1]]);
  return tex;
};

/** Static (non-skinned) clone of a GLB scene with shadows. */
export const Prop: React.FC<{ gltf: GLTF; castShadow?: boolean; onClone?: (o: THREE.Object3D) => void } & Record<string, unknown>> = ({
  gltf, castShadow = true, onClone, ...rest
}) => {
  const obj = useMemo(() => {
    const o = gltf.scene.clone(true);
    o.traverse((n) => {
      const m = n as THREE.Mesh;
      if (m.isMesh) {
        m.castShadow = castShadow;
        m.receiveShadow = true;
        m.material = (m.material as THREE.Material).clone();
      }
    });
    onClone?.(o);
    return o;
  }, [gltf]);
  return <primitive object={obj} {...rest} />;
};

/** Light a subset of a house's Window_* glass meshes (warm emissive) — night shots. */
export const lightWindows = (lit: number[], color = 0xffc47a, intensity = 5.5) => (o: THREE.Object3D) => {
  o.traverse((n) => {
    const m = n as THREE.Mesh;
    if (!m.isMesh || !n.name.startsWith("Window_")) return;
    const idx = Number(n.name.split("_")[1]);
    const mat = m.material as THREE.MeshStandardMaterial;
    if (lit.includes(idx)) {
      mat.emissive = new THREE.Color(color);
      mat.emissiveIntensity = intensity;
      mat.color = new THREE.Color(0x553311);
      mat.toneMapped = false;
    }
  });
};

// ------------------------------------------------------------------ post-processing + render-on-change
/**
 * Owns the frame render: camera placement, then RenderPass -> UnrealBloom -> OutputPass (ACES tone map + sRGB).
 * @remotion/three only redraws on frame change, so we also redraw when async assets finish (deps).
 */
export const Renderer: React.FC<{
  deps: unknown[]; camera: { pos: THREE.Vector3; target: THREE.Vector3; fov: number; roll?: number };
  bloom?: { strength: number; radius: number; threshold: number }; exposure?: number; background?: THREE.Color | null;
  /** assets ready (GLBs loaded); capture waits for this AND for all textures */
  ready?: boolean;
}> = ({ deps, camera, ready = true, bloom = { strength: 0.6, radius: 0.5, threshold: 0.85 }, exposure = 1.0, background = null }) => {
  const { gl, scene, camera: cam, size } = useThree();
  const [handle] = useState(() => delayRender("Renderer"));
  const composer = useMemo(() => {
    gl.toneMapping = THREE.ACESFilmicToneMapping;
    gl.shadowMap.enabled = true;
    gl.shadowMap.type = THREE.PCFShadowMap;
    const c = new EffectComposer(gl);
    c.addPass(new RenderPass(scene, cam));
    c.addPass(new UnrealBloomPass(new THREE.Vector2(size.width, size.height), bloom.strength, bloom.radius, bloom.threshold));
    c.addPass(new OutputPass());
    return c;
  }, [gl, scene, cam]);
  const draw = () => {
    gl.toneMappingExposure = exposure;
    scene.background = background;
    const c = cam as THREE.PerspectiveCamera;
    c.fov = camera.fov;
    c.position.copy(camera.pos);
    c.up.set(0, 1, 0);
    c.lookAt(camera.target);
    if (camera.roll) c.rotateZ(camera.roll);
    c.updateProjectionMatrix();
    composer.setSize(size.width, size.height);
    composer.render();
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useLayoutEffect(draw, [...deps, camera.pos.x, camera.pos.y, camera.pos.z, camera.target.x, camera.target.y, camera.target.z, camera.fov]);
  // priority > 0 takes over R3F's default render, so the frame Remotion captures always goes through the composer
  useFrame(draw, 1);
  // hold the capture until assets and every texture have arrived, then draw once more
  const readyRef = useMemo(() => ({ v: ready }), []);
  readyRef.v = ready;
  useLayoutEffect(() => {
    let id = 0;
    let settled = 0;
    const tick = () => {
      if (!readyRef.v || texLoading.n > 0) { settled = 0; id = requestAnimationFrame(tick); return; }
      if (settled++ < 2) { id = requestAnimationFrame(tick); return; }   // let freshly mounted textures register
      draw();
      id = requestAnimationFrame(() => continueRender(handle));
    };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [handle]);
  return null;
};

// ------------------------------------------------------------------ ground, sprites, fx
export const TexPlane: React.FC<{ tex: string; size: [number, number]; repeat?: [number, number]; position: [number, number, number];
  rotation?: [number, number, number]; rough?: number; color?: number; transparent?: boolean; opacity?: number; receive?: boolean }> = ({
  tex, size, repeat = [1, 1], position, rotation = [-Math.PI / 2, 0, 0], rough = 0.95, color = 0xffffff, transparent = false, opacity = 1, receive = true,
}) => {
  const t = useTex(tex, repeat);
  return (
    <mesh position={position} rotation={rotation} receiveShadow={receive}>
      <planeGeometry args={size} />
      <meshStandardMaterial map={t} roughness={rough} color={color} transparent={transparent} opacity={opacity} depthWrite={!transparent} />
    </mesh>
  );
};

export const Sprites: React.FC<{ tex: string; items: { p: [number, number, number]; s: number; o?: number; rot?: number }[];
  color?: number; additive?: boolean; depthTest?: boolean }> = ({ tex, items, color = 0xffffff, additive = false, depthTest = true }) => {
  const t = useTex(tex);
  return (
    <group>
      {items.map((it, i) => (
        <sprite key={i} position={it.p} scale={[it.s, it.s, 1]}>
          <spriteMaterial map={t} color={color} transparent opacity={it.o ?? 1} rotation={it.rot ?? 0} depthWrite={false} depthTest={depthTest}
            blending={additive ? THREE.AdditiveBlending : THREE.NormalBlending} />
        </sprite>
      ))}
    </group>
  );
};

/** Low drifting fog banks (sprites), deterministic per seed and time. */
export const FogBanks: React.FC<{ seed: number; t: number; area: [number, number, number, number]; y?: number; n?: number; color?: number; o?: number }> = ({
  seed, t, area, y = 1.5, n = 26, color = 0xa9b6d8, o = 0.28,
}) => {
  const items = useMemo(() => {
    const r = rng(seed);
    return Array.from({ length: n }, () => ({ x: area[0] + r() * (area[1] - area[0]), z: area[2] + r() * (area[3] - area[2]), s: 10 + r() * 14, v: 0.3 + r() * 0.6 }));
  }, [seed, n]);
  return <Sprites tex="env_fog.png" color={color} items={items.map((f) => ({ p: [f.x + f.v * t, y + f.s * 0.18, f.z], s: f.s, o }))} />;
};
