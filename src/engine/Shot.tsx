import { ThreeCanvas } from "@remotion/three";
import { useMemo } from "react";
import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Character, type ClipLayer } from "../lib/Character";
import { CarrierWithBabyPuppy, HumanWithCarrier, MailmanWithPram } from "../lib/Ensembles";
import { VIDEO } from "../lib/video";
import { FogBanks, Prop, Renderer, Sprites, TexPlane, rng, useAssets } from "../scenes/kit";
import { MapleStreet, type StreetAssets } from "../scenes/story001/MapleStreet";
import { ContactShadow } from "./ContactShadow";
import { at, noise1, type Track } from "./interp";
import { ACTOR_ASSETS, ASSETS, SET_ASSETS } from "./registry";

// ------------------------------------------------------------------ JSON schema (see docs/engine.md)
type V3 = [number, number, number];
export type LayerJ = { clip: string; speed?: number; offset?: number; bones?: string[]; loop?: boolean };
export type ActorJ = {
  type: "character" | "prop" | "mailman_pram" | "human_carrier" | "carrier_baby_puppy";
  asset?: string;
  position?: Track<number[]>; rotation?: Track<number[]> | Track<number>; scale?: number;
  layers?: LayerJ[]; expression?: Track<string>; glow?: Track<number>; wheel?: Track<number>; groundSnap?: boolean;
  puppyLayers?: LayerJ[]; puppyExpression?: Track<string>; babyExpression?: Track<string>; puppyPos?: V3; puppyRot?: number;
  contactShadow?: { size: [number, number]; opacity?: number; offset?: V3 };
  tremble?: { amp: number; freq: number };
};
export type LightJ = {
  type: "spot" | "point"; pos: Track<number[]>; target?: Track<number[]>; color?: number | string; intensity: Track<number>;
  angle?: number; penumbra?: number; distance?: number; decay?: number; shadow?: boolean;
};
export type FxJ =
  | { type: "moths"; center: Track<number[]>; n?: number; radius?: number; seed?: number }
  | { type: "fog"; area: [number, number, number, number]; y?: number; n?: number; o?: number; color?: number | string; seed?: number; drift?: number }
  | { type: "dust"; box: [number, number, number, number, number, number]; n?: number; seed?: number; color?: number | string; size?: number };
export type ShotJ = {
  id: string;
  set: { type: string; [k: string]: unknown };
  /** extra textured ground planes (driveways, paths) */
  planes?: { tex: string; size: [number, number]; repeat?: [number, number]; position: V3; color?: number | string }[];
  props?: { asset: string; position: V3; rotation?: number; scale?: number; contactShadow?: { size: [number, number]; opacity?: number } }[];
  env: {
    hemi: [number | string, number | string, number];
    dir?: { pos: V3; color: number | string; intensity: number; shadow?: { size: number; map?: number; bias?: number; center?: V3 } };
    fog?: [number | string, number, number]; background: number | string;
    bloom: { strength: number; radius: number; threshold: number }; exposure?: number;
  };
  grade?: { vignette?: number; wash?: string };
  lights?: LightJ[];
  camera: { pos: Track<number[]>; target: Track<number[]>; fov: Track<number>; shake?: { amp: number; freq: number } };
  actors?: ActorJ[];
  fx?: FxJ[];
};

const col = (c: number | string | undefined, d = 0xffffff) => (c === undefined ? d : typeof c === "string" ? new THREE.Color(c).getHex() : c);
const sec = (f: number) => f / VIDEO.fps;
const layersAt = (ls: LayerJ[] | undefined, f: number): ClipLayer[] | undefined =>
  ls?.map((l) => ({ clip: l.clip, time: (l.offset ?? 0) + sec(f) * (l.speed ?? 1), bones: l.bones, loop: l.loop }));

/** every logical asset a shot needs (set + props + actors) */
export const shotAssets = (s: ShotJ) => {
  const names = new Set<string>(SET_ASSETS[s.set.type] ?? []);
  s.props?.forEach((p) => names.add(p.asset));
  s.actors?.forEach((a) => {
    if (a.asset) names.add(a.asset);
    (ACTOR_ASSETS[a.type] ?? []).forEach((n) => names.add(n));
  });
  return Object.fromEntries([...names].map((n) => [n, ASSETS[n]])) as Record<string, string>;
};

// ------------------------------------------------------------------ sets (code-defined, parameterised from JSON)
const SetView: React.FC<{ set: ShotJ["set"]; a: Record<string, GLTF>; f: number }> = ({ set, a, f }) => {
  const p = set as Record<string, any>;
  if (set.type === "maple_street") {
    return <MapleStreet a={a as unknown as StreetAssets} night={!!p.night} zFrom={p.zFrom} zTo={p.zTo} seed={p.seed} deadLampAt={p.deadLampAt}
      drivewayAt={p.drivewayAt} noLamps={p.noLamps} clear={p.clear} litIntensity={p.litIntensity} allLitWithDogs={p.allLitWithDogs}
      leaves={p.leaves} reveal={p.reveal ? { f, ...p.reveal } : undefined} />;
  }
  if (set.type === "wall_window") {
    return <Prop gltf={a.wall_window} onClone={(o) => o.traverse((x) => {
      const m = x as THREE.Mesh;
      if (m.isMesh && x.name === "Glass") {
        const mat = m.material as THREE.MeshStandardMaterial;
        mat.transparent = true; mat.opacity = p.glassOpacity ?? 0.14; mat.roughness = 0.35; mat.depthWrite = false; m.castShadow = false;
      }
    })} />;
  }
  if (set.type === "bedroom_kid") {
    return (
      <group>
        <Prop gltf={a.bedroom_kid} />
        {/* outside, one storey down: dewy lawn, pram tracks leading away, a fence line */}
        <TexPlane tex="env_grass.png" size={[200, 200]} repeat={[20, 20]} position={[0, -10, -100]} color={0xa9c0b8} />
        <TexPlane tex="env_pram_tracks.png" size={[7, 60]} position={[3.4, -9.95, -40]} transparent color={0x223018} />
        {[-24, -16, -8, 0, 8, 16, 24].map((x) => <Prop key={x} gltf={a.fence} position={[x + 3, -10, -58]} />)}
      </group>
    );
  }
  if (set.type === "ground") {
    return <TexPlane tex={p.tex ?? "env_concrete.png"} size={p.size ?? [40, 40]} repeat={p.repeat ?? [4, 4]} position={[0, 0, 0]} color={col(p.color)} />;
  }
  return null;
};

// ------------------------------------------------------------------ actors
const ActorView: React.FC<{ j: ActorJ; a: Record<string, GLTF>; f: number; i: number }> = ({ j, a, f, i }) => {
  const pos = at(j.position, f, [0, 0, 0]) as number[];
  const r = at(j.rotation as Track<number[]>, f, [0, 0, 0] as number[]);
  const rot = (typeof r === "number" ? [0, r, 0] : r) as number[];
  let off = [0, 0, 0];
  if (j.tremble) {
    const t = sec(f) * j.tremble.freq;
    off = [noise1(t, i * 3 + 1) * j.tremble.amp, 0, noise1(t, i * 3 + 2) * j.tremble.amp];
  }
  const layers = layersAt(j.layers, f);
  const expr = at(j.expression, f, "neutral") as string;
  let body: React.ReactNode = null;
  if (j.type === "character") {
    body = <Character gltf={a[j.asset!]} clipLayers={layers} expression={expr} glow={at(j.glow, f, 1) as number} groundSnap={j.groundSnap ?? true} />;
  } else if (j.type === "prop") {
    body = <Prop gltf={a[j.asset!]} />;
  } else if (j.type === "mailman_pram") {
    body = <MailmanWithPram mailman={a.mailman} pram={a.pram} layers={layers} glow={at(j.glow, f, 1) as number} wheelAngle={at(j.wheel, f, 0) as number} />;
  } else if (j.type === "human_carrier") {
    body = <HumanWithCarrier human={a[j.asset!]} carrier={a.carrier} baby={a.baby} puppy={a.golden_puppy} layers={layers} expression={expr} />;
  } else if (j.type === "carrier_baby_puppy") {
    body = <CarrierWithBabyPuppy carrier={a.carrier} baby={a.baby} puppy={a.golden_puppy} puppyLayers={layersAt(j.puppyLayers, f)}
      puppyExpr={at(j.puppyExpression, f, "puppy") as string} babyExpr={at(j.babyExpression, f, "sleep") as string}
      puppyPos={j.puppyPos} puppyRot={j.puppyRot} />;
  }
  return (
    <group position={[pos[0] + off[0], pos[1], pos[2] + off[2]]} rotation={[rot[0], rot[1] + off[1], rot[2]]} scale={j.scale ?? 1}>
      {j.contactShadow ? <ContactShadow size={j.contactShadow.size} opacity={j.contactShadow.opacity} position={j.contactShadow.offset} /> : null}
      {body}
    </group>
  );
};

// ------------------------------------------------------------------ fx
const FxView: React.FC<{ j: FxJ; f: number }> = ({ j, f }) => {
  const t = sec(f);
  const seeds = useMemo(() => {
    const r = rng((j as { seed?: number }).seed ?? 1);
    return Array.from({ length: 64 }, () => [r(), r(), r(), r()]);
  }, [j]);
  if (j.type === "moths") {
    const c = at(j.center, f) as number[];
    const R = j.radius ?? 2.4;
    return <Sprites tex="env_moth.png" color={0xf1e6d0} items={seeds.slice(0, j.n ?? 9).map(([a, b, c2, d]) => {
      const ang = a * 6.28 + t * (1.5 + b * 2);
      const rad = R * (0.55 + c2 * 0.6);
      return { p: [c[0] + Math.cos(ang) * rad, c[1] - 0.8 + d * 2.2 + Math.sin(t * 7 + a * 9) * 0.15, c[2] + Math.sin(ang) * rad * 0.6] as V3, s: 0.42 };
    })} />;
  }
  if (j.type === "fog") {
    return <FogBanks seed={j.seed ?? 5} t={t * (j.drift ?? 1)} area={j.area} y={j.y} n={j.n} o={j.o} color={col(j.color, 0xa9b6d8)} />;
  }
  if (j.type === "dust") {
    const [x0, x1, y0, y1, z0, z1] = j.box;
    return <Sprites tex="env_fog.png" additive color={col(j.color, 0xfff3dc)} items={seeds.slice(0, j.n ?? 30).map(([a, b, c2, d]) => ({
      p: [x0 + a * (x1 - x0) + Math.sin(t * 0.7 + d * 6) * 0.3, y0 + ((b + t * 0.03 * (0.5 + d)) % 1) * (y1 - y0), z0 + c2 * (z1 - z0)] as V3,
      s: (j.size ?? 0.22) * (0.6 + d * 0.8), o: 0.55,
    }))} />;
  }
  return null;
};

// ------------------------------------------------------------------ shot
export const ShotView: React.FC<{ shot: ShotJ; f: number }> = ({ shot, f }) => {
  const { a, ready } = useAssets(shotAssets(shot));
  const env = shot.env;
  const camPos = at(shot.camera.pos, f) as number[];
  const camTgt = at(shot.camera.target, f) as number[];
  let shake = [0, 0, 0];
  if (shot.camera.shake) {
    const t = sec(f) * shot.camera.shake.freq;
    shake = [noise1(t, 11) * shot.camera.shake.amp, noise1(t, 12) * shot.camera.shake.amp, 0];
  }
  const cam = {
    pos: new THREE.Vector3(camPos[0] + shake[0], camPos[1] + shake[1], camPos[2]),
    target: new THREE.Vector3(...(camTgt as V3)),
    fov: at(shot.camera.fov, f) as number,
  };
  const targets = useMemo(() => (shot.lights ?? []).map(() => new THREE.Object3D()), [shot]);
  const d = env.dir;
  const sh = d?.shadow;
  return (
    <ThreeCanvas width={VIDEO.width} height={VIDEO.height} shadows camera={{ fov: cam.fov, near: 0.1, far: 900 }}>
      {env.fog ? <fog attach="fog" args={[col(env.fog[0]), env.fog[1], env.fog[2]]} /> : null}
      <hemisphereLight args={[col(env.hemi[0]), col(env.hemi[1]), env.hemi[2]]} />
      {d ? (
        <directionalLight position={d.pos} intensity={d.intensity} color={col(d.color)} castShadow={!!sh}
          shadow-mapSize-width={sh?.map ?? 1024} shadow-mapSize-height={sh?.map ?? 1024} shadow-bias={sh?.bias ?? -0.0005}
          shadow-normalBias={0.04} shadow-camera-left={-(sh?.size ?? 30)} shadow-camera-right={sh?.size ?? 30}
          shadow-camera-top={sh?.size ?? 30} shadow-camera-bottom={-(sh?.size ?? 30)} shadow-camera-far={400}
          />
      ) : null}
      {(shot.lights ?? []).map((l, i) => {
        const tg = at(l.target, f, [0, 0, 0]) as number[];
        targets[i].position.set(tg[0], tg[1], tg[2]);
        const p = at(l.pos, f) as V3;
        return l.type === "spot" ? (
          <group key={i}>
            <primitive object={targets[i]} />
            <spotLight position={p} target={targets[i]} angle={l.angle ?? 0.3} penumbra={l.penumbra ?? 0.6} intensity={at(l.intensity, f) as number}
              distance={l.distance ?? 60} decay={l.decay ?? 1.6} color={col(l.color)} castShadow={!!l.shadow}
              shadow-mapSize-width={1024} shadow-mapSize-height={1024} shadow-bias={-0.0004} />
          </group>
        ) : (
          <pointLight key={i} position={p} intensity={at(l.intensity, f) as number} distance={l.distance ?? 20} decay={l.decay ?? 1.6} color={col(l.color)} />
        );
      })}
      {ready ? (
        <group>
          <SetView set={shot.set} a={a as Record<string, GLTF>} f={f} />
          {(shot.planes ?? []).map((p, i) => (
            <TexPlane key={`pl${i}`} tex={p.tex} size={p.size} repeat={p.repeat} position={p.position} color={col(p.color)} />
          ))}
          {(shot.props ?? []).map((p, i) => (
            <group key={i} position={p.position} rotation={[0, p.rotation ?? 0, 0]} scale={p.scale ?? 1}>
              {p.contactShadow ? <ContactShadow size={p.contactShadow.size} opacity={p.contactShadow.opacity} /> : null}
              <Prop gltf={(a as Record<string, GLTF>)[p.asset]} />
            </group>
          ))}
          {(shot.actors ?? []).map((j, i) => <ActorView key={i} j={j} a={a as Record<string, GLTF>} f={f} i={i} />)}
          {(shot.fx ?? []).map((j, i) => <FxView key={i} j={j} f={f} />)}
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={env.bloom} exposure={env.exposure ?? 1} background={new THREE.Color(col(env.background))} />
    </ThreeCanvas>
  );
};
