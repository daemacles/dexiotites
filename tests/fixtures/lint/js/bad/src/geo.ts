import { hypot } from "./math";

export interface Point {
  x: number;
  y: number;
}

export function area(widthM: number, heightM: number): number {
  return widthM * heightM;
}

/**
 * Perimeter of an axis-aligned rectangle.
 *
 * @param widthM - Extent along x, in metres.
 */
export function perimeter(widthM: number, heightM: number): number {
  return 2 * (widthM + heightM);
}

export const distance = (a: Point, b: Point): number => hypot(a.x - b.x, a.y - b.y);

/** Collects points. */
export class Track {
  add(point: Point): void {}

  get length(): number {
    return 0;
  }
}
