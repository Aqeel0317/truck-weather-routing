"""Small geometry helpers. Points are (latitude, longitude) in degrees, distances are miles."""

from math import asin, cos, hypot, radians, sin, sqrt

Point = tuple[float, float]

EARTH_RADIUS_MILES = 3958.8
MILES_PER_DEGREE = 69.0


def distance_miles(a: Point, b: Point) -> float:
    lat_a, lon_a, lat_b, lon_b = map(radians, (*a, *b))
    h = sin((lat_b - lat_a) / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(sqrt(h))


def interpolate(a: Point, b: Point, fraction: float) -> Point:
    return a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction


def offset_sideways(point: Point, start: Point, end: Point, miles: float) -> Point:
    """Move a point at right angles to the start-end line. Negative miles go the other way."""
    lon_scale = cos(radians(point[0]))
    north = end[0] - start[0]
    east = (end[1] - start[1]) * lon_scale
    length = hypot(north, east) or 1
    degrees = miles / MILES_PER_DEGREE
    return (
        point[0] + degrees * east / length,
        point[1] - degrees * north / length / lon_scale,
    )


def simplify(points: list[Point], tolerance: float) -> list[Point]:
    """Douglas-Peucker line simplification. Tolerance is in degrees."""
    if len(points) < 3:
        return list(points)

    keep = {0, len(points) - 1}
    pending = [(0, len(points) - 1)]
    while pending:
        first, last = pending.pop()
        if last - first < 2:
            continue
        gaps = [
            _distance_to_line(points[i], points[first], points[last])
            for i in range(first + 1, last)
        ]
        widest = max(gaps)
        if widest > tolerance:
            middle = first + 1 + gaps.index(widest)
            keep.add(middle)
            pending += [(first, middle), (middle, last)]
    return [points[i] for i in sorted(keep)]


def _distance_to_line(point: Point, a: Point, b: Point) -> float:
    dy, dx = b[0] - a[0], b[1] - a[1]
    length_squared = dx * dx + dy * dy
    if not length_squared:
        return hypot(point[0] - a[0], point[1] - a[1])
    along = ((point[0] - a[0]) * dy + (point[1] - a[1]) * dx) / length_squared
    along = max(0.0, min(1.0, along))
    return hypot(point[0] - a[0] - along * dy, point[1] - a[1] - along * dx)
