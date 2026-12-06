/**
 * @file
 * Plane geometry helpers for the survey grid.
 */
#pragma once

/** Helpers for plane geometry on the survey grid. */
namespace geo {

double area(double width_m, double height_m);

/**
 * Perimeter of an axis-aligned rectangle.
 *
 * @param width_m Extent along x, in metres.
 */
double perimeter(double width_m, double height_m);

/** A point on the survey grid. */
struct Point {
    double x_m;
    double y_m;  ///< Northward offset from the origin, in metres.
};

}  // namespace geo
