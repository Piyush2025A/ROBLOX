import { ThreeCanvas } from "@remotion/three";
import { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, useVideoConfig } from "remotion";
import { useGlb } from "../lib/GlbModel";
import { Character } from "../lib/Character";
import { RenderOnChange } from "../lib/RenderOnChange";
import { CarrierWithBabyPuppy, MailmanWithPram } from "../lib/Ensembles";

export type PreviewProps = {
  asset: string;                       // GLB name in public/characters/
  view?: number;                       // model yaw in degrees (0 front, 45, 90 side, 180 back)
  framing?: "full" | "head" | "bust" | "wide";
  expression?: string;
  clip?: string;
  clipTime?: number;
  lighting?: "studio" | "night";
  attach?: "none" | "pram" | "carrier_baby_puppy";
  bg?: string;
  /** camera elevation in degrees (0 = eye level, 90 = top-down) */
  elevation?: number;
};

/** Single 360x640 still used for character design sheets (real engine: R3F + Three.js in Remotion). */
export const CharacterPreview: React.FC<PreviewProps> = ({
  asset, view = 0, framing = "full", expression = "neutral", clip, clipTime = 0,
  lighting = "studio", attach = "none", bg, elevation = 4.6,
}) => {
  const { width, height } = useVideoConfig();
  const main = useGlb(`characters/${asset}.glb`);
  const pram = useGlb("characters/pram.glb");
  const carrier = useGlb("characters/carrier.glb");
  const baby = useGlb("characters/baby.glb");
  const puppy = useGlb("characters/golden_puppy.glb");

  const frame = useMemo(() => {
    if (!main) return null;
    const box = new THREE.Box3().setFromObject(main.scene);
    let face: THREE.Vector3 | null = null;
    main.scene.updateMatrixWorld(true);
    main.scene.traverse((o) => {
      if (o.name === "Face" && (o as THREE.Mesh).isMesh) {
        const g = (o as THREE.Mesh).geometry;
        g.computeBoundingBox();
        face = g.boundingBox!.getCenter(new THREE.Vector3()).applyMatrix4(o.matrixWorld);
      }
    });
    return { box, face: face as THREE.Vector3 | null };
  }, [main]);

  const ready = main && pram && carrier && baby && puppy && frame;
  const aspect = width / height;
  const fov = 30;
  let target = new THREE.Vector3(0, 2.6, 0);
  let dist = 20;
  if (frame) {
    const size = frame.box.getSize(new THREE.Vector3());
    const center = frame.box.getCenter(new THREE.Vector3());
    const t = Math.tan(THREE.MathUtils.degToRad(fov / 2));
    if ((framing === "head" || framing === "bust") && frame.face) {
      const r = asset.includes("puppy") || asset === "baby" ? 0.75 : asset === "mailman" ? 1.6 : 1.05;
      target = frame.face.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), THREE.MathUtils.degToRad(view));
      dist = (r * 1.25) / t;
      if (framing === "bust") {
        // medium shot as used in the storyboard (waist/chest up): face sits in the upper third
        dist = (r * 3.4) / t;
        target.y -= r * 1.1;
      }
    } else {
      const extra = attach === "pram" ? 1.35 : 1;
      const h = Math.max(size.y, (Math.max(size.x, size.z) * extra) / aspect) * (framing === "wide" ? 1.5 : 1.12);
      target = new THREE.Vector3(0, center.y, attach === "pram" ? 1.6 : 0);
      dist = h / 2 / t;
    }
  }
  const night = lighting === "night";
  const yaw = THREE.MathUtils.degToRad(view);
  const el = THREE.MathUtils.degToRad(elevation);
  const camPos: [number, number, number] = [0, target.y + dist * Math.sin(el), target.z + dist * Math.cos(el)];

  return (
    <AbsoluteFill style={{ background: bg ?? (night ? "linear-gradient(#0b1430,#1b2340)" : "linear-gradient(#cfe3f3,#f3ede2)") }}>
      <ThreeCanvas
        width={width}
        height={height}
        shadows
        gl={{ alpha: true, antialias: true }}
        camera={{ fov, position: camPos, near: 0.1, far: 400 }}
        onCreated={({ gl }) => {
          gl.shadowMap.type = THREE.PCFShadowMap;
        }}
      >
        <RenderOnChange
          deps={[ready, camPos.join(","), target.toArray().join(","), view, expression, clip, clipTime, elevation]}
          onRender={({ camera }) => {
            camera.position.set(...camPos);
            camera.lookAt(target);
            camera.updateProjectionMatrix();
          }}
        />
        {night ? (
          <>
            <hemisphereLight args={[0x3b4f86, 0x10131c, 0.55]} />
            <directionalLight position={[-6, 14, 8]} intensity={0.5} color={0x9fb4ff} castShadow
              shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-12} shadow-camera-right={12}
              shadow-camera-top={14} shadow-camera-bottom={-4} shadow-bias={-0.0008} shadow-normalBias={0.09} />
            <fog attach="fog" args={[0x1b2340, 18, 70]} />
          </>
        ) : (
          <>
            <hemisphereLight args={[0xe8f0ff, 0x7a6a58, 1.15]} />
            <directionalLight position={[-6, 14, 10]} intensity={2.3} color={0xfff2e0} castShadow
              shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-12} shadow-camera-right={12}
              shadow-camera-top={14} shadow-camera-bottom={-4} shadow-bias={-0.0008} shadow-normalBias={0.09} />
            <directionalLight position={[7, 9, -10]} intensity={1.4} color={0xd6e6ff} />
          </>
        )}
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow position={[0, 0, 0]}>
          <circleGeometry args={[30, 64]} />
          <meshStandardMaterial color={night ? 0x2a2f3e : 0xd9d2c4} roughness={1} />
        </mesh>
        {ready ? (
          <group rotation={[0, yaw, 0]}>
            {attach === "pram" ? (
              <MailmanWithPram mailman={main} pram={pram} clip={clip} clipTime={clipTime} glow={night ? 1.2 : 1} wheelAngle={0.4} />
            ) : attach === "carrier_baby_puppy" ? (
              <CarrierWithBabyPuppy carrier={carrier} baby={baby} puppy={puppy} puppyClip={clip ?? "lie"} puppyTime={clipTime}
                puppyExpr={expression} />
            ) : (
              <Character gltf={main} expression={expression} clip={clip} clipTime={clipTime} glow={night ? 1.2 : 1}
                groundSnap={asset !== "pram" && asset !== "carrier"} />
            )}
          </group>
        ) : null}
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
