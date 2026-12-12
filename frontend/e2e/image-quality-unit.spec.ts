import { expect, test } from "@playwright/test";

import {
  BLUR_VARIANCE_FLOOR,
  MIN_CONTRAST_STDDEV,
  WORK_EDGE_PX,
  contrastStdDev,
  isBlurred,
  laplacianVariance,
  type GreyPlane
} from "../lib/imageQuality";

function seededRandom(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function plane(width: number, height: number, fill: (x: number, y: number) => number): GreyPlane {
  const data = new Uint8ClampedArray(width * height);
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) data[y * width + x] = fill(x, y);
  }
  return { data, width, height };
}

function checkerboard(width: number, height: number, cell: number, amplitude = 255): GreyPlane {
  const mid = 128 - amplitude / 2;
  return plane(width, height, (x, y) =>
    (Math.floor(x / cell) + Math.floor(y / cell)) % 2 === 0 ? mid + amplitude : mid
  );
}

function pinkNoise(width: number, height: number, seed: number, amplitude = 1): GreyPlane {
  const random = seededRandom(seed);
  const field = new Float64Array(width * height);
  for (let octave = 0; octave < 7; octave += 1) {
    const step = 1 << (6 - octave);
    const weight = 1 / (octave + 1);
    const cols = Math.ceil(width / step) + 2;
    const rows = Math.ceil(height / step) + 2;
    const grid = new Float64Array(cols * rows);
    for (let index = 0; index < grid.length; index += 1) grid[index] = random() * 2 - 1;
    for (let y = 0; y < height; y += 1) {
      const gy = y / step;
      const y0 = Math.floor(gy);
      const fy = gy - y0;
      for (let x = 0; x < width; x += 1) {
        const gx = x / step;
        const x0 = Math.floor(gx);
        const fx = gx - x0;
        const a = grid[y0 * cols + x0];
        const b = grid[y0 * cols + x0 + 1];
        const c = grid[(y0 + 1) * cols + x0];
        const d = grid[(y0 + 1) * cols + x0 + 1];
        const top = a + (b - a) * fx;
        const bottom = c + (d - c) * fx;
        field[y * width + x] += (top + (bottom - top) * fy) * weight;
      }
    }
  }
  let min = Infinity;
  let max = -Infinity;
  for (const value of field) {
    if (value < min) min = value;
    if (value > max) max = value;
  }
  const span = max - min || 1;
  return plane(width, height, (x, y) => {
    const normalised = (field[y * width + x] - min) / span;
    return 128 + (normalised - 0.5) * 255 * amplitude;
  });
}

function boxBlur(source: GreyPlane, radius: number, passes = 3): GreyPlane {
  let current = source;
  for (let pass = 0; pass < passes; pass += 1) {
    const horizontal = plane(current.width, current.height, (x, y) => {
      let total = 0;
      let count = 0;
      for (let offset = -radius; offset <= radius; offset += 1) {
        const sx = Math.min(current.width - 1, Math.max(0, x + offset));
        total += current.data[y * current.width + sx];
        count += 1;
      }
      return total / count;
    });
    current = plane(horizontal.width, horizontal.height, (x, y) => {
      let total = 0;
      let count = 0;
      for (let offset = -radius; offset <= radius; offset += 1) {
        const sy = Math.min(horizontal.height - 1, Math.max(0, y + offset));
        total += horizontal.data[sy * horizontal.width + x];
        count += 1;
      }
      return total / count;
    });
  }
  return current;
}

const W = WORK_EDGE_PX;
const H = Math.round((WORK_EDGE_PX * 3) / 4);

test.describe("imageQuality — measured calibration of the blur threshold", () => {
  test("sharp and blurred populations are separated by more than an order of magnitude", () => {
    const realistic = { photoLike: pinkNoise(W, H, 1337), photoLikeAlt: pinkNoise(W, H, 90210) };
    const synthetic = { checkerboard8: checkerboard(W, H, 8), checkerboard4: checkerboard(W, H, 4) };

    const score = (image: GreyPlane) => ({ blur: laplacianVariance(image), contrast: contrastStdDev(image) });
    const sharpScores = Object.fromEntries(Object.entries(realistic).map(([name, i]) => [name, score(i)]));
    const blurredScores = Object.fromEntries(
      Object.entries(realistic).flatMap(([name, image]) =>
        [1, 2, 4].map((radius) => [`${name}~blur${radius}`, score(boxBlur(image, radius))] as const)
      )
    );

    console.log("SHARP (photo-like) ", JSON.stringify(sharpScores));
    console.log("BLURRED            ", JSON.stringify(blurredScores));
    console.log(
      "SYNTHETIC CEILING  ",
      JSON.stringify(Object.fromEntries(Object.entries(synthetic).map(([n, i]) => [n, score(i)])))
    );

    const worstSharp = Math.min(...Object.values(sharpScores).map((entry) => entry.blur));
    const bestBlurred = Math.max(...Object.values(blurredScores).map((entry) => entry.blur));

    expect(worstSharp).toBeGreaterThan(BLUR_VARIANCE_FLOOR * 10);
    expect(bestBlurred).toBeLessThan(BLUR_VARIANCE_FLOOR);
    expect(worstSharp / Math.max(bestBlurred, 1)).toBeGreaterThan(100);

    for (const image of Object.values(synthetic)) {
      expect(laplacianVariance(image)).toBeGreaterThan(BLUR_VARIANCE_FLOOR * 100);
    }
  });

  test("a sharp but LOW-CONTRAST photograph is never called blurred", () => {
    const flat = pinkNoise(W, H, 1337, 0.28);
    const measured = { blurScore: laplacianVariance(flat), contrast: contrastStdDev(flat) };
    console.log("LOW-CONTRAST SHARP", JSON.stringify(measured));

    expect(measured.blurScore).toBeLessThan(BLUR_VARIANCE_FLOOR);
    expect(measured.contrast).toBeLessThan(MIN_CONTRAST_STDDEV);
    expect(isBlurred(measured)).toBe(false);
  });
});
