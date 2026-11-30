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

/**
 * Deterministic character instance: clones the GLB (skeleton-safe), poses it at `clipTime`,
 * swaps the decal face by UV offset into the 4x4 atlas, and adds a halo to glowing parts.
 */
export const Character: React.FC<CharacterProps & ThreeElements["group"]> = ({
  gltf, expression = "neutral", clip, clipTime = 0, glow = 1, wheelAngle = 0, ...group
}) => {
  const scene = useMemo(() => {
    const s = skeletonClone(gltf.scene) as THREE.Object3D;
    s.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        m.castShadow = true;
        m.receiveShadow = true;
        m.frustumCulled = false;
        m.material = (m.material as THREE.Material).clone();
      }
    });
    return s;
  }, [gltf]);

  // face decal: pick atlas cell
  useMemo(() => {
    scene.traverse((o) => {
      const atlas = (o.userData?.faceAtlas as "human" | "dog" | undefined);
      const mesh = o as THREE.Mesh;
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
    scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (o.userData?.glow === undefined || o.userData.__halo || !mesh.isMesh) return;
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
      const mk = (scale: number, opacity: number, color: number) => {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color, transparent: true,
          depthWrite: false, blending: THREE.AdditiveBlending, opacity }));
        sp.scale.set(scale, scale, 1);
        sp.position.copy(local);
        anchor.add(sp);
      };
      mk(4.2, 0.9 * glow, 0xfff1d6);
      mk(11, 0.4 * glow, 0xffd9a0);
      const light = new THREE.PointLight(0xffe2b0, 40 * glow, 16, 1.5);
      light.position.copy(local);
      anchor.add(light);
      o.userData.__halo = true;
    });
  }, [scene, glow]);

  // animation: sample the clip at clipTime (no clocks)
  useMemo(() => {
    const mixer = new THREE.AnimationMixer(scene);
    const c = clip ? gltf.animations.find((a: THREE.AnimationClip) => a.name === clip) : undefined;
    if (c) {
      const action = mixer.clipAction(c);
      action.play();
      mixer.setTime(Math.min(clipTime, c.duration - 1e-4));
    }
    scene.traverse((o) => {
      if (o.name.startsWith("Wheel_")) o.rotation.x = wheelAngle;
    });
    scene.updateMatrixWorld(true);
  }, [scene, gltf, clip, clipTime, wheelAngle]);

  return (
    <group {...group}>
      <primitive object={scene} />
    </group>
  );
};
