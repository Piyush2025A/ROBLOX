import { useMemo } from "react";
import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Prop, TexPlane, lightWindows, rng, useTex } from "../kit";

/** Maple Street layout (Three.js units; road runs along Z; houses face the road). Reused by every street shot. */
export type StreetAssets = Record<"house_blue" | "house_cream" | "house_sage" | "house_red" | "lamp_on" | "lamp_off" |
  "fence" | "mailbox" | "maple_autumn" | "maple_green", GLTF>;

export const HOUSE_SPACING = 40;
export const HOUSE_X = 40;
const VARIANTS = ["house_blue", "house_cream", "house_sage", "house_red"] as const;
// upper/lower window centres in house space (from blender/lib/env.py: w=22, d=16, storey 9.5, foundation 1.2)
const WIN: Record<number, [number, number]> = { 0: [-6.6, 6.43], 1: [6.6, 6.43], 2: [-7.26, 15.45], 3: [0, 15.45], 4: [7.26, 15.45] };

const Silhouette: React.FC<{ kind: string; idx: number }> = ({ kind, idx }) => {
  const t = useTex(`env_dog_sil_${kind}.png`);
  const [x, y] = WIN[idx];
  return (
    <mesh position={[x + 0.6, y - 0.9, 8.1]}>
      <planeGeometry args={[3.6, 3.6]} />
      <meshBasicMaterial map={t} transparent depthWrite={false} toneMapped={false} />
    </mesh>
  );
};

export const House: React.FC<{ gltf: GLTF; lit?: number[]; dogs?: Record<number, string>; litColor?: number; litIntensity?: number } & Record<string, unknown>> = ({
  gltf, lit = [], dogs = {}, litColor, litIntensity, ...g
}) => (
  <group {...g}>
    <Prop gltf={gltf} onClone={lightWindows(lit, litColor, litIntensity)} />
    {Object.entries(dogs).map(([i, k]) => <Silhouette key={i} kind={k} idx={Number(i)} />)}
  </group>
);

export const MapleStreet: React.FC<{
  a: StreetAssets; night: boolean; zFrom?: number; zTo?: number; seed?: number; allLitWithDogs?: boolean;
  deadLampAt?: [number, number]; leaves?: "autumn" | "green"; skipHouseAt?: number[];
  /** houses (side*z key) whose +Z-side fence is removed to make room for a driveway */
  drivewayAt?: number[];
  noLamps?: boolean;
  /** keep these ground points clear of trees/mailboxes/lamps (e.g. where a car is parked) */
  clear?: [number, number][];
  litIntensity?: number;
}> = ({ a, night, zFrom = 40, zTo = -260, seed = 7, allLitWithDogs = false, deadLampAt, leaves = "autumn", skipHouseAt = [], drivewayAt = [], noLamps = false, clear = [], litIntensity = 5.5 }) => {
  const blocked = (x: number, z: number) => clear.some(([cx, cz]) => Math.hypot(cx - x, cz - z) < 11);
  const layout = useMemo(() => {
    const r = rng(seed);
    const houses: { side: number; z: number; v: (typeof VARIANTS)[number]; lit: number[]; dogs: Record<number, string> }[] = [];
    let k = 0;
    for (let z = zFrom; z > zTo; z -= HOUSE_SPACING) {
      for (const side of [-1, 1]) {
        const v = VARIANTS[k++ % VARIANTS.length];
        const lit: number[] = [];
        const dogs: Record<number, string> = {};
        if (night) {
          if (allLitWithDogs) {
            const w = [2, 3, 4][Math.floor(r() * 3)];
            lit.push(w);
            dogs[w] = ["flop", "prick", "fold"][Math.floor(r() * 3)];
            if (r() < 0.5) lit.push(r() < 0.5 ? 0 : 1);
          } else if (r() < 0.55) {
            lit.push([0, 1, 2, 3, 4][Math.floor(r() * 5)]);
          }
        }
        houses.push({ side, z, v, lit, dogs });
      }
    }
    return houses;
  }, [night, zFrom, zTo, seed, allLitWithDogs]);
  const sidewalkTex = useTex("env_concrete.png", [1, Math.round((zFrom - zTo + 200) / 6)]);
  const walkTex = useTex("env_concrete.png", [4, 1]);
  const len = zFrom - zTo + 200;
  const zc = (zFrom + zTo) / 2;
  return (
    <group>
      <TexPlane tex="env_grass.png" size={[400, len]} repeat={[40, len / 10]} position={[0, 0, zc]} />
      <TexPlane tex="env_asphalt.png" size={[24, len]} repeat={[3, len / 8]} position={[0, 0.03, zc]} rough={0.9} />
      {Array.from({ length: Math.floor(len / 12) }, (_, i) => (
        <mesh key={i} position={[0, 0.05, zFrom + 60 - i * 12]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[0.45, 5]} />
          <meshStandardMaterial color={0xd9c46a} roughness={0.8} />
        </mesh>
      ))}
      {[-1, 1].map((sd) => (
        <group key={sd}>
          <mesh position={[sd * 15.2, 0.2, zc]} receiveShadow castShadow>
            <boxGeometry args={[6.4, 0.4, len]} />
            <meshStandardMaterial map={sidewalkTex} roughness={0.95} />
          </mesh>
        </group>
      ))}
      {layout.filter((h) => !skipHouseAt.includes(h.z * h.side)).map((h, i) => (
        <group key={i}>
          <House gltf={a[h.v]} lit={h.lit} dogs={h.dogs} litIntensity={litIntensity} position={[h.side * HOUSE_X, 0, h.z]} rotation={[0, -h.side * Math.PI / 2, 0]} />
          {/* front walk + fence either side of it, mailbox, tree */}
          <mesh position={[h.side * 25.5, 0.06, h.z]} rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <planeGeometry args={[13, 4]} />
            <meshStandardMaterial map={walkTex} roughness={0.95} />
          </mesh>
          {[-1, 1].filter((f) => !(f > 0 && drivewayAt.includes(h.z * h.side))).map((f) => (
            <group key={f}>
              <Prop gltf={a.fence} position={[h.side * 19.2, 0, h.z + f * 7]} rotation={[0, Math.PI / 2, 0]} />
              <Prop gltf={a.fence} position={[h.side * 19.2, 0, h.z + f * 15]} rotation={[0, Math.PI / 2, 0]} />
            </group>
          ))}
          {!blocked(h.side * 18.6, h.z + 3.6) && (
            <Prop gltf={a.mailbox} position={[h.side * 18.6, 0, h.z + 3.6]} rotation={[0, -h.side * Math.PI / 2, 0]} />)}
          {!blocked(h.side * 26, h.z - HOUSE_SPACING / 2) && (
            <Prop gltf={leaves === "autumn" ? a.maple_autumn : a.maple_green} position={[h.side * 26, 0, h.z - HOUSE_SPACING / 2]}
              rotation={[0, i * 1.3, 0]} />)}
        </group>
      ))}
      {!noLamps && Array.from({ length: Math.floor((zFrom - zTo) / 60) + 1 }, (_, i) => zFrom - 10 - i * 60).flatMap((z) =>
        [-1, 1].map((sd) => {
          const dead = deadLampAt && Math.abs(deadLampAt[0] - sd * 13.5) < 1 && Math.abs(deadLampAt[1] - z) < 30;
          return <Prop key={`${sd}${z}`} gltf={night && !dead ? a.lamp_on : a.lamp_off}
            position={dead ? [deadLampAt![0], 0, deadLampAt![1]] : [sd * 13.5, 0, z]} rotation={[0, -sd * Math.PI / 2, 0]} />;
        }))}
    </group>
  );
};

/** Warm pools under lit street lamps + window practicals near the camera (point lights are expensive: keep few). */
export const NightPracticals: React.FC<{ lamps: [number, number, number][]; windows?: [number, number, number][] }> = ({ lamps, windows = [] }) => (
  <group>
    {lamps.map((p, i) => <pointLight key={`l${i}`} position={p} color={0xffc98a} intensity={90} distance={30} decay={1.6} />)}
    {windows.map((p, i) => <pointLight key={`w${i}`} position={p} color={0xffb870} intensity={45} distance={22} decay={1.6} />)}
  </group>
);

export const nightSky = new THREE.Color(0x141c38);
