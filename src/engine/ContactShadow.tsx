import { useMemo } from "react";
import * as THREE from "three";

let tex: THREE.CanvasTexture | null = null;
const shadowTex = () => {
  if (tex) return tex;
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d")!;
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, "rgba(0,0,0,0.85)");
  grd.addColorStop(0.45, "rgba(0,0,0,0.45)");
  grd.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = grd;
  g.fillRect(0, 0, 128, 128);
  tex = new THREE.CanvasTexture(c);
  return tex;
};

/**
 * Soft ambient-occlusion blob under a character or prop: grounds feet/paws/wheels where shadow maps are too
 * coarse (CPU WebGL keeps shadow maps small). Sits just above the ground plane, never casts.
 */
export const ContactShadow: React.FC<{ size: [number, number]; opacity?: number; y?: number; position?: [number, number, number] }> = ({
  size, opacity = 0.55, y = 0.04, position = [0, 0, 0],
}) => {
  const mat = useMemo(() => new THREE.MeshBasicMaterial({ map: shadowTex(), transparent: true, depthWrite: false, opacity, toneMapped: false }), [opacity]);
  return (
    <mesh position={[position[0], y + position[1], position[2]]} rotation={[-Math.PI / 2, 0, 0]} material={mat} renderOrder={1}>
      <planeGeometry args={size} />
    </mesh>
  );
};
