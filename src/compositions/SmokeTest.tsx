import { ThreeCanvas } from "@remotion/three";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { useGlb } from "../lib/GlbModel";

type Props = { glbUrl: string; caption: string };

/** Minimal end-to-end check: Blender GLB + Three.js lighting/shadows + frame-synced camera + caption. */
export const SmokeTest: React.FC<Props> = ({ glbUrl, caption }) => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();
  const gltf = useGlb(glbUrl);

  const angle = interpolate(frame, [0, durationInFrames], [0, Math.PI * 2]);
  const pop = spring({ frame, fps, config: { damping: 12 } });

  return (
    <AbsoluteFill style={{ backgroundColor: "#7ec8f0" }}>
      <ThreeCanvas
        width={width}
        height={height}
        shadows
        camera={{ fov: 40, position: [0, 2.2, 7.5] }}
        onCreated={({ camera }) => camera.lookAt(0, 1.6, 0)}
      >
        <ambientLight intensity={0.6} />
        <directionalLight
          position={[4, 8, 5]}
          intensity={2.2}
          castShadow
          shadow-mapSize-width={1024}
          shadow-mapSize-height={1024}
          shadow-bias={-0.0005}
          shadow-normalBias={0.03}
        />
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[20, 20]} />
          <meshStandardMaterial color="#4caf50" />
        </mesh>
        {gltf ? (
          <group rotation={[0, angle, 0]}>
            <primitive object={gltf.scene} />
          </group>
        ) : null}
      </ThreeCanvas>
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 90 }}>
        <div
          style={{
            transform: `scale(${pop})`,
            fontFamily: "Arial Black, Arial, sans-serif",
            fontSize: 30,
            fontWeight: 900,
            color: "white",
            WebkitTextStroke: "2px black",
            textAlign: "center",
          }}
        >
          {caption}
          <div style={{ fontSize: 14, WebkitTextStroke: "1px black" }}>frame {frame}</div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
