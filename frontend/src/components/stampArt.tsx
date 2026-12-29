import type { ReactNode } from "react";

interface StampArt {
  background: string;
  color: string;
  drawing: ReactNode;
}

const RED = { background: "#c4122f", color: "#ffffff" };
const BLACK = { background: "#1c1a14", color: "#ffcb05" };
const GREEN = { background: "#00694a", color: "#ffe07a" };
const PINK = { background: "#f3a9bd", color: "#7a0f27" };
const LEAF = { background: "#cfe3b4", color: "#1d4a30" };
const PLUM = { background: "#6d2360", color: "#ffd9e6" };

/** Classes: `a` main shape, `b` cut-out, `c` lighter shape, `s` thick line, `t` cut-out line. */
export const STAMP_ART: StampArt[] = [
  // Radio
  { ...RED, drawing: <><path className="s" d="M68 34 86 8" /><rect className="a" x="8" y="32" width="84" height="50" rx="7" /><circle className="b" cx="34" cy="57" r="16" /><circle className="a" cx="34" cy="57" r="6" /><path className="b" d="M58 43h25v9H58Z" /><circle className="b" cx="64" cy="66" r="5" /><circle className="b" cx="78" cy="66" r="5" /></> },
  // Bicycle
  { ...LEAF, drawing: <><circle className="s" cx="25" cy="64" r="17" /><circle className="s" cx="75" cy="64" r="17" /><path className="s" d="M25 64 40 36h27l8 28M40 36l12 28 15-28M25 64h27M34 30h13M67 36l-3-11h11" /></> },
  // Tomato plant
  { ...PINK, drawing: <><path className="s" d="M50 64V18" /><path className="a" d="M50 44C30 46 20 36 20 22c18-1 30 7 30 22Zm0-12c2-14 12-20 28-20 1 14-9 24-28 20Z" /><path className="a" d="M28 62h44l-6 26H34Z" /><circle className="c" cx="66" cy="48" r="8" /></> },
  // Key
  { ...BLACK, drawing: <><circle className="a" cx="30" cy="50" r="20" /><circle className="b" cx="30" cy="50" r="8" /><path className="a" d="M46 45h46v10h-6v12h-9V55h-7v9h-9v-9H46Z" /></> },
  // Teacup
  { ...PLUM, drawing: <><path className="a" d="M16 40h54v16c0 15-9 24-27 24S16 71 16 56Z" /><path className="s" d="M70 46h7c12 0 12 18 0 18h-8M34 30c-6-7 6-10 0-18M52 30c-6-7 6-10 0-18" /><path className="c" d="M10 84h66v6H10Z" /></> },
  // Umbrella
  { ...GREEN, drawing: <><path className="a" d="M50 14c24 0 40 17 40 38-7-8-19-8-27 0-7-8-19-8-26 0-8-8-20-8-27 0 0-21 16-38 40-38Z" /><path className="s" d="M50 46v32c0 12 16 12 16 1" /></> },
  // Dog
  { ...PLUM, drawing: <><path className="a" d="M50 18c16 0 26 11 26 32S66 86 50 86 24 71 24 50s10-32 26-32Z" /><path className="c" d="M31 20C18 18 8 30 10 52c1 10 13 10 16 0 2-8 3-20 5-32Zm38 0c13-2 23 10 21 32-1 10-13 10-16 0-2-8-3-20-5-32Z" /><ellipse className="b" cx="50" cy="67" rx="14" ry="12" /><ellipse className="a" cx="50" cy="61" rx="6" ry="4" /><circle className="b" cx="40" cy="45" r="4" /><circle className="b" cx="60" cy="45" r="4" /></> },
  // Map
  { ...LEAF, drawing: <><path className="a" d="m8 26 28-9v60L8 86Zm56 0 28-9v60l-28 9Z" /><path className="c" d="m36 17 28 9v60l-28-9Z" /><path className="t" d="M18 70c10-22 22 6 32-16s16-6 30-24" /><circle className="b" cx="80" cy="31" r="5" /></> },
  // Muted bell
  { ...PINK, drawing: <><path className="a" d="M50 12c-18 0-23 15-23 32 0 14-9 18-11 26h68c-2-8-11-12-11-26 0-17-5-32-23-32Z" /><circle className="a" cx="50" cy="79" r="8" /><path className="b" d="M12 82 82 10l6 6L18 88Z" /></> },
  // Bread
  { ...GREEN, drawing: <><path className="a" d="M10 62C10 34 28 24 50 24s40 10 40 38c0 12-6 17-15 17H25c-9 0-15-5-15-17Z" /><path className="b" d="M28 36c7 3 11 12 11 24-8-4-13-13-11-24Zm19-5c7 4 11 14 10 27-8-5-12-16-10-27Zm20 3c6 5 9 13 7 24-7-5-10-14-7-24Z" /></> },
  // Candle
  { ...RED, drawing: <><path className="a" d="M50 8c10 12 12 18 12 23a12 12 0 0 1-24 0c0-5 2-11 12-23ZM38 48h24v32H38Z" /><path className="b" d="M50 24c4 5 5 7 5 9a5 5 0 0 1-10 0c0-2 1-4 5-9Z" /><path className="c" d="M22 80h56v8H22Z" /></> },
  // Train
  { ...BLACK, drawing: <><path className="a" d="M24 28c0-10 8-16 26-16s26 6 26 16v38c0 7-5 11-11 11H35c-6 0-11-4-11-11Z" /><path className="b" d="M32 28h36v20H32Z" /><circle className="b" cx="36" cy="63" r="5" /><circle className="b" cx="64" cy="63" r="5" /><path className="s" d="M36 80 24 95M64 80l12 15M31 87h38" /></> },
];
