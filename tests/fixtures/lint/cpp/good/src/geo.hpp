/**
 * @file
 * Plane geometry helpers for the survey grid.
 */
#pragma once

/** Helpers for plane geometry on the survey grid. */
namespace geo {

/**
 * Area of an axis-aligned rectangle.
 *
 * @param width_m  Extent along x, in metres. Must not be negative.
 * @param height_m Extent along y, in metres. Must not be negative.
 * @return The area in square metres.
 */
double area(double width_m, double height_m);

/** A point on the survey grid. */
struct Point {
    double x_m;  ///< Eastward offset from the origin, in metres.
    double y_m;  ///< Northward offset from the origin, in metres.
};

}  // namespace geo
