"""Just enough geometry to say which district a charger stands in."""
import json

import numpy as np


def load(path, prefix="DE"):
    """District outlines as {id: [polygon, ...]}, a polygon being [outer ring, hole, ...]."""
    shapes = {}
    for feature in json.load(open(path, encoding="utf-8"))["features"]:
        key, geometry = feature["properties"]["id"], feature["geometry"]
        if key.startswith(prefix):
            parts = geometry["coordinates"]
            parts = [parts] if geometry["type"] == "Polygon" else parts
            shapes[key] = [[np.array(ring, float) for ring in polygon] for polygon in parts]
    return shapes


def in_ring(ring, x, y):
    """Count how often a line going east from each point crosses the ring: odd means inside."""
    inside = np.zeros(len(x), bool)
    for (x1, y1), (x2, y2) in zip(ring[:-1], ring[1:]):
        if y1 != y2:
            crosses = (y1 > y) != (y2 > y)
            inside ^= crosses & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return inside


def locate(shapes, x, y):
    """The district id for every point, or '' where the point is in none of them."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    found = np.full(len(x), "", object)
    for key, polygons in shapes.items():
        for polygon in polygons:
            low, high = polygon[0].min(axis=0), polygon[0].max(axis=0)
            near = np.flatnonzero((x >= low[0]) & (x <= high[0]) & (y >= low[1]) & (y <= high[1]))
            inside = in_ring(polygon[0], x[near], y[near])
            for hole in polygon[1:]:
                inside &= ~in_ring(hole, x[near], y[near])
            found[near[inside]] = key
    return found


def neighbours(shapes):
    """Districts that share a stretch of border. The outlines meet in exactly the same corners."""
    owners = {}
    for key, polygons in shapes.items():
        for polygon in polygons:
            for ring in polygon:
                for a, b in zip(ring[:-1], ring[1:]):
                    owners.setdefault(frozenset((tuple(a), tuple(b))), set()).add(key)
    result = {key: set() for key in shapes}
    for keys in owners.values():
        for key in keys:
            result[key] |= keys - {key}
    return result
