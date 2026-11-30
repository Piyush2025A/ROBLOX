import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Character, usePosedCharacter } from "./Character";

/**
 * The Mailman pushing/standing at his pram. The pram is scaled and placed so its handle bar sits exactly
 * between the Mailman's gloves (Hand.L/Hand.R attach points), whatever the clip/frame — no hand-tuned offsets.
 */
export const MailmanWithPram: React.FC<{
  mailman: GLTF; pram: GLTF; clip?: string; clipTime?: number; glow?: number; wheelAngle?: number;
}> = ({ mailman, pram, clip = "stand_pram", clipTime = 0, glow = 1, wheelAngle = 0 }) => {
  const mm = usePosedCharacter(mailman, { clip, clipTime, glow, groundSnap: true });
  const pr = usePosedCharacter(pram, { wheelAngle });
  const l = mm.attach("Hand.L");
  const r = mm.attach("Hand.R");
  const handle = (pr.extras.handle as number[] | undefined) ?? [0, 3.42, -2.35];
  let pos: [number, number, number] = [0, 0, 4];
  let scale = 1;
  if (l && r) {
    const mid = l.clone().add(r).multiplyScalar(0.5);
    const gripDrop = 0.18;                              // bar sits in the palm, slightly below the glove centre
    scale = (mid.y - gripDrop) / handle[1];
    pos = [mid.x - handle[0] * scale, 0, mid.z - handle[2] * scale];
  }
  return (
    <group>
      <primitive object={mm.scene} />
      <group position={pos} scale={scale}>
        <primitive object={pr.scene} />
      </group>
    </group>
  );
};

/** Shot-5 composition: newborn asleep on the carrier pad, puppy curled against the baby's side. */
export const CarrierWithBabyPuppy: React.FC<{
  carrier: GLTF; baby: GLTF; puppy: GLTF; puppyClip?: string; puppyTime?: number; puppyExpr?: string; babyExpr?: string;
}> = ({ carrier, baby, puppy, puppyClip = "lie", puppyTime = 0.4, puppyExpr = "sleep", babyExpr = "sleep" }) => (
  <group>
    <Character gltf={carrier} />
    {/* baby lies on its back, head on the raised pad under the canopy (-Z end) */}
    <Character gltf={baby} expression={babyExpr} clip="sleep" clipTime={0.5}
      position={[-0.2, 0.8, 0.5]} rotation={[-Math.PI / 2, 0, 0]} scale={0.7} />
    {/* puppy curled alongside, facing the baby's head, chin near the baby's shoulder */}
    <Character gltf={puppy} expression={puppyExpr} clip={puppyClip} clipTime={puppyTime} groundSnap
      position={[0.36, 0.53, 0.25]} rotation={[0, Math.PI - 0.25, 0]} scale={0.46} />
  </group>
);
