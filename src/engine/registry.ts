/** Logical asset names used by scene JSON -> GLB paths in public/. Add new assets here, not in shot code. */
export const ASSETS: Record<string, string> = {
  // characters + character props
  mailman: "characters/mailman.glb", pram: "characters/pram.glb", dad: "characters/dad.glb", mom: "characters/mom.glb",
  baby: "characters/baby.glb", carrier: "characters/carrier.glb", beagle: "characters/beagle.glb",
  golden_puppy: "characters/golden_puppy.glb", golden_adult: "characters/golden_adult.glb",
  labrador_black: "characters/labrador_black.glb", chihuahua: "characters/chihuahua.glb", basset: "characters/basset.glb",
  // environments
  house_blue: "env/house_blue.glb", house_cream: "env/house_cream.glb", house_sage: "env/house_sage.glb", house_red: "env/house_red.glb",
  lamp_on: "env/street_lamp_on.glb", lamp_off: "env/street_lamp_off.glb", fence: "env/picket_fence.glb", mailbox: "env/mailbox.glb",
  maple_autumn: "env/maple_autumn.glb", maple_green: "env/maple_green.glb", car: "env/station_wagon.glb",
  wall_window: "env/wall_window.glb", bedroom_kid: "env/bedroom_kid.glb",
};

export const STREET_SET = ["house_blue", "house_cream", "house_sage", "house_red", "lamp_on", "lamp_off", "fence", "mailbox", "maple_autumn", "maple_green"];

/** assets each set type needs (actors add their own) */
export const SET_ASSETS: Record<string, string[]> = {
  maple_street: STREET_SET,
  wall_window: ["wall_window"],
  bedroom_kid: ["bedroom_kid", "fence"],
  ground: [],
};

/** assets each actor type needs (besides `asset`) */
export const ACTOR_ASSETS: Record<string, string[]> = {
  character: [], prop: [],
  mailman_pram: ["mailman", "pram"],
  human_carrier: ["carrier", "baby", "golden_puppy"],
  carrier_baby_puppy: ["carrier", "baby", "golden_puppy"],
};
