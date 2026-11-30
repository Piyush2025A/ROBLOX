import { ThreeCanvas } from "@remotion/three";
import { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import timeline from "../../../stories/001-the-night-mailman/timeline.json";
import { Character } from "../../lib/Character";
import { CarrierWithBabyPuppy, HumanWithCarrier, MailmanWithPram } from "../../lib/Ensembles";
import { WordCaption, Grade } from "../Caption";
import { FogBanks, Prop, Renderer, Sprites, TexPlane, rng, useAssets } from "../kit";
import { MapleStreet, NightPracticals, type StreetAssets } from "./MapleStreet";

const STREET = {
  house_blue: "env/house_blue.glb", house_cream: "env/house_cream.glb", house_sage: "env/house_sage.glb", house_red: "env/house_red.glb",
  lamp_on: "env/street_lamp_on.glb", lamp_off: "env/street_lamp_off.glb", fence: "env/picket_fence.glb", mailbox: "env/mailbox.glb",
  maple_autumn: "env/maple_autumn.glb", maple_green: "env/maple_green.glb",
};
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const ease = (x: number) => x * x * (3 - 2 * x);

type ShotProps = { f: number; n: number };   // frame within the shot, shot length in frames

// ------------------------------------------------------------------ shot 1: the Mailman on Maple Street (frame 0)
const Shot1: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets({ ...STREET, mailman: "characters/mailman.glb", pram: "characters/pram.glb" });
  const k = ease(f / n);
  const t = f / 24;
  const flicker = f >= 8 && f <= 10 ? 0.35 : 1;        // globe flickers on "stops"
  const moths = useMemo(() => {
    const r = rng(11);
    return Array.from({ length: 9 }, () => ({ a: r() * 6.28, rad: 1.4 + r() * 1.8, y: -0.8 + r() * 2.2, sp: 1.5 + r() * 2 }));
  }, []);
  const cam = { pos: V(7 - 0.3 * k, 2.6, 23 - 0.8 * k), target: V(-8.6, 7.4, -1), fov: 36 };
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 34, near: 0.5, far: 600 }}>
      <fog attach="fog" args={[0x1d284c, 60, 260]} />
      <hemisphereLight args={[0x4a5c96, 0x10131f, 0.9]} />
      <directionalLight position={[-40, 60, -60]} intensity={0.9} color={0x9fb2ff} castShadow shadow-mapSize-width={1024}
        shadow-mapSize-height={1024} shadow-camera-left={-40} shadow-camera-right={40} shadow-camera-top={40} shadow-camera-bottom={-40} shadow-bias={-0.0006} />
      {ready ? (
        <group>
          <MapleStreet a={a as unknown as StreetAssets} night zFrom={40} zTo={-280} seed={3} deadLampAt={[-13.5, -6]} />
          <NightPracticals lamps={[[13.5, 13, -70], [-13.5, 13, -130], [13.5, 13, -190]]} windows={[[-28, 15, -40], [28, 6, -80]]} />
          <group position={[-8.5, 0, -1]} rotation={[0, 0.35, 0]}>
            <MailmanWithPram mailman={a.mailman} pram={a.pram} clip="stand_pram" clipTime={0.4 + t * 0.3} glow={2.2 * flicker} wheelAngle={0.3} />
          </group>
          <Sprites tex="env_moth.png" additive={false} color={0xf1e6d0}
            items={moths.map((m) => ({ p: [-8.5 + Math.cos(m.a + t * m.sp) * m.rad, 9.2 + m.y + Math.sin(t * 7 + m.a) * 0.15, Math.sin(m.a + t * m.sp) * m.rad * 0.6 - 0.6], s: 0.42 }))} />
          <FogBanks seed={5} t={t} area={[-30, 30, -60, 12]} y={0.6} n={22} o={0.22} />
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.55, radius: 0.5, threshold: 0.85 }} exposure={1.15} background={new THREE.Color(0x1d284c)} />
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ shot 2: beagle frozen at the dark window
const Shot2: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets({ wall: "env/wall_window.glb", beagle: "characters/beagle.glb" });
  const k = f / n;
  const cam = { pos: V(1.9, 7.2, 6.4 - 0.5 * ease(k)), target: V(1.5, 6.6, -1.6), fov: 27 };
  const beamX = -3.5 + 7 * k;                       // the Mailman's light slides across the face
  const target = useMemo(() => new THREE.Object3D(), []);
  target.position.set(1.5 + beamX * 0.2, 7.0, -1.1);
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 30, near: 0.2, far: 200 }}>
      <hemisphereLight args={[0x2a3766, 0x07080d, 0.35]} />
      <directionalLight position={[-20, 30, 30]} intensity={0.35} color={0x8ea4ff} />
      <primitive object={target} />
      {/* faint cool fill from the street so the frozen face reads even outside the beam */}
      <pointLight position={[1.6, 7.6, 2.5]} color={0x9fb2ff} intensity={7} distance={8} decay={1.5} />
      <spotLight position={[beamX, 9.5, 22]} target={target} angle={0.12} penumbra={0.8} intensity={26} distance={60} decay={1.6}
        color={0xf6f1e4} castShadow shadow-mapSize-width={1024} shadow-mapSize-height={1024} shadow-bias={-0.0004} />
      {ready ? (
        <group>
          <Prop gltf={a.wall} onClone={(o) => o.traverse((x) => {
            const m = x as THREE.Mesh;
            if (m.isMesh && x.name === "Glass") {
              const mat = m.material as THREE.MeshStandardMaterial;
              mat.transparent = true; mat.opacity = 0.14; mat.roughness = 0.35; mat.depthWrite = false; m.castShadow = false;
            }
          })} />
          {/* sits on the deep interior sill (top y=4.6), nose 0.6 behind the glass */}
          <group position={[1.45, 4.62, -2.25]}>
            <Character gltf={a.beagle} clip="sit" clipTime={0.5} expression="scared" groundSnap />
          </group>
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.4, radius: 0.4, threshold: 0.92 }} exposure={1.0} background={new THREE.Color(0x0d1226)} />
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ shot 3: the empty bed at dawn
const Shot3: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets({ room: "env/bedroom_kid.glb", fence: "env/picket_fence.glb", tree: "env/maple_autumn.glb" });
  const k = ease(f / n);
  const cam = { pos: V(9.5 + 1.2 * k, 15 + 0.8 * k, 15.5 + 1.8 * k), target: V(0.2, 3.6, -5.2), fov: 50 };
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 44, near: 0.2, far: 400 }}>
      <fog attach="fog" args={[0xc8d3e6, 40, 160]} />
      <hemisphereLight args={[0xb9c9ea, 0x3a3328, 0.75]} />
      <directionalLight position={[22, 26, -40]} intensity={2.4} color={0xd8e4ff} castShadow shadow-mapSize-width={1024}
        shadow-mapSize-height={1024} shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} shadow-bias={-0.0005} />
      <pointLight position={[3.6, 7, -9]} color={0xcad8ff} intensity={30} distance={22} />
      {ready ? (
        <group>
          <Prop gltf={a.room} />
          {/* outside, one storey down: dewy lawn with the pram tracks leading away, fence, tree */}
          <TexPlane tex="env_grass.png" size={[200, 200]} repeat={[20, 20]} position={[0, -10, -100]} color={0xa9c0b8} />
          <TexPlane tex="env_pram_tracks.png" size={[7, 60]} position={[3.4, -9.95, -40]} transparent color={0x223018} />
          {[-24, -16, -8, 0, 8, 16, 24].map((x) => <Prop key={x} gltf={a.fence} position={[x + 3, -10, -58]} />)}
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.45, radius: 0.5, threshold: 0.82 }} exposure={1.05} background={new THREE.Color(0xc8d3e6)} />
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ shot 4: sunny driveway homecoming
const Shot4: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets({ ...STREET, car: "env/station_wagon.glb", dad: "characters/dad.glb", mom: "characters/mom.glb",
    carrier: "characters/carrier.glb", baby: "characters/baby.glb", puppy: "characters/golden_puppy.glb" });
  const t = f / 24;
  // the family's house is the left-side house at street z=0 (front faces +X, porch steps reach x~-31)
  const cam = { pos: V(-20.5, 5.4, 49), target: V(-24.6, 5.4, 16), fov: 44 };
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 46, near: 0.5, far: 600 }}>
      <fog attach="fog" args={[0xcfe3f5, 90, 360]} />
      <hemisphereLight args={[0xcfe6ff, 0x6b5a40, 1.1]} />
      <directionalLight position={[50, 70, 50]} intensity={2.8} color={0xfff0d6} castShadow shadow-mapSize-width={2048}
        shadow-mapSize-height={2048} shadow-camera-left={-60} shadow-camera-right={60} shadow-camera-top={60} shadow-camera-bottom={-60} shadow-bias={-0.0005} />
      {ready ? (
        <group>
          <MapleStreet a={a as unknown as StreetAssets} night={false} zFrom={80} zTo={-200} seed={9} leaves="green" drivewayAt={[0]} noLamps
            clear={[[-27, 16]]} />
          {/* driveway on the lawn beside the house, wagon nose toward the road, rear-left door open toward the house */}
          <TexPlane tex="env_concrete.png" size={[24, 10]} repeat={[4, 2]} position={[-30, 0.08, 16]} />
          <Prop gltf={a.car} position={[-27, 0, 16]} rotation={[0, -Math.PI / 2, 0]} />
          <group position={[-25.5, 0, 23.2]} rotation={[0, 0.55, 0]}>
            <HumanWithCarrier human={a.dad} carrier={a.carrier} baby={a.baby} puppy={a.puppy} clip="carry" clipTime={0.3} expression="grin" />
          </group>
          <group position={[-20.6, 0, 28.5]} rotation={[0, 0.05, 0]}>
            <Character gltf={a.mom} clip="wave" clipTime={(t * 1.2) % 1} expression="grin" groundSnap />
          </group>
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.35, radius: 0.5, threshold: 0.9 }} exposure={1.0} background={new THREE.Color(0x9fcbf0)} />
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ shot 5: into the carrier (baby + puppy)
const Shot5: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets({ carrier: "characters/carrier.glb", baby: "characters/baby.glb", puppy: "characters/golden_puppy.glb" });
  const k = ease(f / n);
  const cam = { pos: V(0.9, 6.2 - 0.9 * k, 3.4 - 0.5 * k), target: V(0.1, 0.7, 0.15), fov: 38 };
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 38, near: 0.1, far: 200 }}>
      <hemisphereLight args={[0xd8ecff, 0x6b5a40, 1.0]} />
      <directionalLight position={[-6, 14, 5]} intensity={2.6} color={0xfff0d6} castShadow shadow-mapSize-width={1024}
        shadow-mapSize-height={1024} shadow-camera-left={-6} shadow-camera-right={6} shadow-camera-top={6} shadow-camera-bottom={-6} shadow-bias={-0.0004} />
      {ready ? (
        <group>
          <TexPlane tex="env_concrete.png" size={[40, 40]} repeat={[4, 4]} position={[0, 0, 0]} />
          <CarrierWithBabyPuppy carrier={a.carrier} baby={a.baby} puppy={a.puppy} puppyClip="head_lift" puppyTime={0.55 + (f / n) * 0.9} puppyExpr="puppy" />
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.35, radius: 0.6, threshold: 0.88 }} exposure={1.05} background={new THREE.Color(0xd9d2c4)} />
    </ThreeCanvas>
  );
};

// ------------------------------------------------------------------ shot 6: aerial over Maple Street, a dog in every lit window
const Shot6: React.FC<ShotProps> = ({ f, n }) => {
  const { a, ready } = useAssets(STREET);
  const k = ease(f / n);
  const cam = { pos: V(10, 64 - 14 * k, 30 - 6 * k), target: V(-30, 6, -56), fov: 44 };
  return (
    <ThreeCanvas width={360} height={640} shadows camera={{ fov: 42, near: 1, far: 900 }}>
      <fog attach="fog" args={[0x1a2346, 160, 520]} />
      <hemisphereLight args={[0x4a5c96, 0x10131f, 0.85]} />
      <directionalLight position={[-60, 80, -40]} intensity={0.8} color={0x9fb2ff} castShadow shadow-mapSize-width={2048}
        shadow-mapSize-height={2048} shadow-camera-left={-90} shadow-camera-right={90} shadow-camera-top={140} shadow-camera-bottom={-140} shadow-bias={-0.0008} />
      {ready ? (
        <group>
          <MapleStreet a={a as unknown as StreetAssets} night allLitWithDogs zFrom={40} zTo={-280} seed={21} litIntensity={2.6} />
          <NightPracticals lamps={[[-13.5, 13, 30], [13.5, 13, -30], [-13.5, 13, -90], [13.5, 13, -150], [-13.5, 13, -210]]} />
        </group>
      ) : null}
      <Renderer ready={ready} deps={[ready, f]} camera={cam} bloom={{ strength: 0.7, radius: 0.5, threshold: 0.75 }} exposure={1.15} background={new THREE.Color(0x1a2346)} />
    </ThreeCanvas>
  );
};

const SHOTS = [Shot1, Shot2, Shot3, Shot4, Shot5, Shot6];
const GRADES = [
  { vignette: 0.55, wash: "rgba(40,60,140,0.35)" }, { vignette: 0.6, wash: "rgba(30,40,110,0.3)" }, { vignette: 0.4, wash: "rgba(120,150,210,0.25)" },
  { vignette: 0.3, wash: "rgba(255,190,120,0.18)" }, { vignette: 0.32, wash: "rgba(255,200,140,0.2)" }, { vignette: 0.55, wash: "rgba(40,60,140,0.35)" },
];

/** Story 001 opening (first 6 shots). Shot boundaries and caption words come from the storyboard timeline. */
export const Story001Opening: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const shots = timeline.shots.slice(0, SHOTS.length);
  const i = Math.max(0, shots.findIndex((s) => frame >= s.start_f && frame <= s.end_f));
  const s = shots[i];
  const Shot = SHOTS[i];
  const sec = frame / fps;
  const word = timeline.words.find((w) => sec >= w.s && sec < w.e + 0.12)?.w ?? null;
  return (
    <AbsoluteFill style={{ backgroundColor: "#0a0d18" }}>
      <Shot f={frame - s.start_f} n={s.end_f - s.start_f + 1} />
      <Grade {...GRADES[i]} />
      <WordCaption word={word} />
    </AbsoluteFill>
  );
};
