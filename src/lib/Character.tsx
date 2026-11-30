import { useMemo } from "react";
import type { ThreeElements } from "@react-three/fiber";
import * as THREE from "three";
import { clone as skeletonClone } from "three/examples/jsm/utils/SkeletonUtils.js";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import atlasIndex from "../../assets/textures/atlas_index.json";

export type CharacterProps = {
  gltf: GLTF;
  /** expression name from assets/textures/atlas_index.json (human or dog list) */
  expression?: string;
  /** animation clip name baked in the GLB (e.g. "walk", "bark") */
  clip?: string;
  /** seconds into the clip; derive from useCurrentFrame() / fps for determinism */
  clipTime?: number;
  /** emissive glow multiplier for nodes tagged `glow` (Mailman's globe) */
  glow?: number;
  /** wheel spin angle (rad) for props with Wheel_* nodes */
  wheelAngle?: number;
};

const glowTexture = (() => {
  let tex: THREE.CanvasTexture | null = null;
  return () => {
    if (tex) return tex;
    const c = document.createElement("canvas");
    c.width = c.height = 128;
    const g = c.getContext("2d")!;
    const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grd.addColorStop(0, "rgba(255,240,210,1)");
    grd.addColorStop(0.25, "rgba(255,225,170,0.55)");
    grd.addColorStop(1, "rgba(255,200,140,0)");
    g.fillStyle = grd;
    g.fillRect(0, 0, 128, 128);
    tex = new THREE.CanvasTexture(c);
    return tex;
  };
})();

/** One animation layer: a baked clip sampled at `time` seconds, optionally limited to some bones. */
export type ClipLayer = { clip: string; time: number; bones?: string[]; loop?: boolean };

export type PoseOptions = {
  /** layered clips (later layers override earlier ones on the bones they own); overrides clip/clipTime */
  layers?: ClipLayer[];
  expression?: string;
  clip?: string;
  clipTime?: number;
  glow?: number;
  wheelAngle?: number;
  /** drop the posed character so its lowest skinned vertex touches y=0 (fixes floating sits/lies) */
  groundSnap?: boolean;
};

export type Posed = {
  scene: THREE.Object3D;
  /** attach point (e.g. "Hand.L") in the coordinates of the character's parent group, after posing */
  attach: (name: string) => THREE.Vector3 | null;
  /** JSON extras on the GLB root/armature (e.g. pram "handle") */
  extras: Record<string, unknown>;
};

const parseExtras = (root: THREE.Object3D) => {
  const out: Record<string, unknown> = {};
  root.traverse((o) => {
    for (const [k, v] of Object.entries(o.userData ?? {})) {
      if (k.startsWith("__")) continue;
      if (typeof v === "string" && (v.startsWith("{") || v.startsWith("["))) {
        try { out[k] = JSON.parse(v); continue; } catch { /* keep raw */ }
      }
      if (!(k in out)) out[k] = v;
    }
  });
  return out;
};

/**
 * Deterministic posing of one GLB instance (no clocks): clone (skeleton-safe), add attach markers at rest
 * pose, pose the clip at clipTime, swap the decal face, add glow halo, optionally snap to the ground.
 */
export const usePosedCharacter = (gltf: GLTF, o: PoseOptions = {}): Posed => {
  const { expression = "neutral", clip, clipTime = 0, glow = 1, wheelAngle = 0, groundSnap = false } = o;
  const layers: ClipLayer[] = o.layers ?? (clip ? [{ clip, time: clipTime }] : []);
  const layerKey = JSON.stringify(layers);
  const { scene, extras, markers } = useMemo(() => {
    const s = skeletonClone(gltf.scene) as THREE.Object3D;
    s.traverse((n) => {
      const m = n as THREE.Mesh;
      if (m.isMesh) {
        m.castShadow = true;
        m.receiveShadow = true;
        m.frustumCulled = false;
        m.material = (m.material as THREE.Material).clone();
      }
    });
    const ex = parseExtras(s);
    // attach markers: rest-pose positions (Three.js coords) re-expressed in their bone's local space
    s.updateMatrixWorld(true);
    const mk: Record<string, THREE.Object3D> = {};
    const pts = (ex.attach ?? {}) as Record<string, { bone: string; pos: number[] }>;
    for (const [name, p] of Object.entries(pts)) {
      // GLTFLoader sanitizes node names ("Arm.L" -> "ArmL"), so look up both spellings
      const bone = s.getObjectByName(p.bone) ?? s.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(p.bone));
      if (!bone) continue;
      const marker = new THREE.Object3D();
      marker.name = `__attach_${name}`;
      marker.position.copy(bone.worldToLocal(new THREE.Vector3(...p.pos)));
      bone.add(marker);
      mk[name] = marker;
    }
    return { scene: s, extras: ex, markers: mk };
  }, [gltf]);

  // face decal: pick atlas cell
  useMemo(() => {
    scene.traverse((n) => {
      const atlas = (n.userData?.faceAtlas as "human" | "dog" | undefined);
      const mesh = n as THREE.Mesh;
      if (!atlas || !mesh.isMesh) return;
      const mat = mesh.material as THREE.MeshStandardMaterial;
      if (!mat.map) return;
      const names: string[] = (atlasIndex as unknown as Record<string, string[]>)[atlas];
      const i = Math.max(0, names.indexOf(expression));
      const map = mat.map.clone();
      map.repeat.set(0.25, 0.25);
      map.offset.set((i % 4) * 0.25, Math.floor(i / 4) * 0.25);
      map.needsUpdate = true;
      mat.map = map;
      mat.transparent = true;
      mat.alphaTest = 0.05;
      mat.depthWrite = false;
      mesh.renderOrder = 2;
      mesh.castShadow = false;
    });
  }, [scene, expression]);

  // glow: emissive intensity + additive halo sprites + warm point light, anchored to the Head bone
  // (glow meshes are rigid-skinned, so their node origin is the character root, not the globe)
  useMemo(() => {
    scene.updateMatrixWorld(true);
    scene.traverse((n) => {
      const mesh = n as THREE.Mesh;
      if (n.userData?.glow === undefined || n.userData.__halo || !mesh.isMesh) return;
      const mat = mesh.material as THREE.MeshStandardMaterial;
      mat.emissiveIntensity = 3 * glow;
      mat.emissive = new THREE.Color(1, 0.96, 0.88);
      mat.toneMapped = false;
      mesh.castShadow = false;
      mesh.geometry.computeBoundingBox();
      const centre = mesh.geometry.boundingBox!.getCenter(new THREE.Vector3()).applyMatrix4(mesh.matrixWorld);
      const skinned = mesh as unknown as THREE.SkinnedMesh;
      const head = skinned.skeleton?.bones.find((b) => b.name === "Head");
      const anchor: THREE.Object3D = head ?? mesh;
      const local = anchor.worldToLocal(centre.clone());
      const sprite = (scale: number, opacity: number, color: number) => {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color, transparent: true,
          depthWrite: false, blending: THREE.AdditiveBlending, opacity }));
        sp.scale.set(scale, scale, 1);
        sp.position.copy(local);
        sp.userData.__noBounds = true;
        anchor.add(sp);
      };
      const h = Math.min(glow, 1);              // halo saturates; emissive keeps scaling with glow
      sprite(4.2, 0.9 * h, 0xfff1d6);
      sprite(7, 0.22 * h, 0xffd9a0);
      const light = new THREE.PointLight(0xffe2b0, 40 * h, 18, 1.5);
      light.position.copy(local);
      anchor.add(light);
      n.userData.__halo = true;
    });
  }, [scene, glow]);

  // animation: sample the clip at clipTime, then ground-snap using skinned vertex positions
  useMemo(() => {
    const parent = scene.parent;
    parent?.remove(scene);
    scene.position.set(0, 0, 0);
    // sample each layer separately (mixers write absolute poses; later layers overwrite the bones they own)
    for (const L of layers) {
      let c = gltf.animations.find((a: THREE.AnimationClip) => a.name === L.clip);
      if (!c) continue;
      if (L.bones) {
        const keep = L.bones.map((b) => THREE.PropertyBinding.sanitizeNodeName(b) + ".");
        c = new THREE.AnimationClip(`${c.name}_mask`, c.duration, c.tracks.filter((t) => keep.some((k) => t.name.startsWith(k))));
      }
      const mixer = new THREE.AnimationMixer(scene);
      mixer.clipAction(c).play();
      const d = c.duration;
      mixer.setTime(L.loop === false ? Math.min(Math.max(L.time, 0), d - 1e-4) : ((L.time % d) + d) % d);
    }
    scene.traverse((n) => {
      if (n.name.startsWith("Wheel_")) n.rotation.x = wheelAngle;
    });
    scene.updateMatrixWorld(true);
    if (groundSnap) {
      let minY = Infinity;
      const v = new THREE.Vector3();
      scene.traverse((n) => {
        const m = n as THREE.SkinnedMesh;
        if (!(m as unknown as THREE.Mesh).isMesh || n.name === "Face" || n.userData?.glow !== undefined) return;
        const pos = m.geometry.attributes.position;
        for (let i = 0; i < pos.count; i += 1) {
          m.getVertexPosition(i, v);
          v.applyMatrix4(m.matrixWorld);
          if (v.y < minY) minY = v.y;
        }
      });
      if (Number.isFinite(minY)) {
        scene.position.y = -minY;
        scene.updateMatrixWorld(true);
      }
    }
    parent?.add(scene);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scene, gltf, layerKey, wheelAngle, groundSnap]);

  const attach = (name: string) => {
    const m = markers[name];
    if (!m) return null;
    const parent = scene.parent;
    parent?.remove(scene);
    scene.updateMatrixWorld(true);
    const p = m.getWorldPosition(new THREE.Vector3());
    parent?.add(scene);
    return p;
  };
  return { scene, attach, extras };
};

/** Character instance as a scene-graph element (see usePosedCharacter). */
export const Character: React.FC<CharacterProps & Omit<PoseOptions, "layers"> & { clipLayers?: ClipLayer[] } & Omit<ThreeElements["group"], "layers">> = ({
  gltf, expression, clip, clipTime, glow, wheelAngle, groundSnap, clipLayers, ...group
}) => {
  const { scene } = usePosedCharacter(gltf, { expression, clip, clipTime, glow, wheelAngle, groundSnap, layers: clipLayers });
  return (
    <group {...group}>
      <primitive object={scene} />
    </group>
  );
};
