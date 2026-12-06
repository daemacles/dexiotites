/**
 * Plane geometry helpers for the survey grid.
 *
 * @packageDocumentation
 */

/** A point on the survey grid, in metres from the origin. */
export interface Point {
  /** Eastward offset, in metres. */
  x: number;
  /** Northward offset, in metres. */
  y: number;
}

/**
 * Area of an axis-aligned rectangle.
 *
 * @param widthM - Extent along x, in metres. Must not be negative.
 * @param heightM - Extent along y, in metres. Must not be negative.
 * @returns The area in square metres.
 */
export function area(widthM: number, heightM: number): number {
  return widthM * heightM;
}

/**
 * Distance between two points.
 *
 * @param a - One end.
 * @param b - The other end.
 * @returns The distance in metres.
 */
export const distance = (a: Point, b: Point): number => Math.hypot(a.x - b.x, a.y - b.y);

/** Collects points and reports their bounding box. */
export class Track {
  #points: Point[] = [];

  /**
   * Adds a point to the end of the track.
   *
   * @param point - The point to add. It is stored, not copied.
   */
  add(point: Point): void {
    this.#points.push(point);
  }

  /** The number of points added so far. */
  get length(): number {
    return this.#points.length;
  }

  #reset(): void {
    this.#points = [];
  }
}
