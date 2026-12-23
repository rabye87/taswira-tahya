// 4.0: the movements a photo can make, and the words the motion models get for them
const KEEP = " Same person, same face, same clothes, same background. Realistic, smooth, natural speed.";
const HANDS = " Natural arms, anatomically correct hands with five clear fingers.";
export const MOVES = {
  wave:   { name: "يسلّم بيدو", ic: "hand", p: "The person raises one hand and waves hello to the camera with a warm smile, then lowers the hand." + HANDS },
  gest:   { name: "يفسّر بيديه", ic: "hand", p: "The person explains something to the camera, moving both hands in relaxed expressive gestures, with small nods and blinks." + HANDS },
  clap:   { name: "يصفّق", ic: "hand", p: "The person claps both hands together happily several times, smiling." + HANDS },
  heart:  { name: "قلب باليدين", ic: "hand", p: "The person brings both hands together in front of the chest, forms a heart shape with the fingers and smiles." + HANDS },
  thumb:  { name: "إبهام لفوق", ic: "hand", p: "The person raises one hand, gives a clear thumbs up to the camera and nods." + HANDS },
  smile:  { name: "يبتسم ويلتفت", ic: "image", p: "The person gently turns the head, looks at the camera, blinks and breaks into a natural smile, breathing softly." },
  walk:   { name: "يمشي", ic: "play", p: "The person walks forward calmly towards the camera, arms swinging naturally." + HANDS },
  dance:  { name: "يشطح", ic: "play", p: "The person dances happily on the spot, moving shoulders, arms and hips to a rhythm." + HANDS },
  scene:  { name: "المنظر يحيا", ic: "spark", p: "The scene comes alive: hair, clothes, leaves, water and clouds move softly in a light breeze.", scene: true },
  cam:    { name: "الكاميرا تقرّب", ic: "film", p: "Slow cinematic camera push-in with gentle depth, subtle natural life in the scene.", scene: true },
};
export function movePrompt(k, extra = "") {
  const m = MOVES[k] || MOVES.wave, x = extra.trim();
  return m.p + (x ? " " + x + "." : "") + (m.scene ? " Keep everything else as in the photo. Realistic, smooth." : KEEP + " Static camera.");
}
export const HANDS_PROMPT = "A person speaking to the camera, lips moving in sync with the words, talking with both hands: relaxed expressive gestures that follow the rhythm of the speech, small nods, blinking, natural breathing." + HANDS + KEEP + " Static camera.";
