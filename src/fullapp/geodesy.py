"""Geodesic helpers for the directional fetch analyzer.

Kept free of Streamlit so they can be unit-tested directly.
"""

import numpy as np
import shapely
from pyproj import Geod

GEOD = Geod(ellps="WGS84")

SECTORS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def bearing_to_sector(b: float) -> str:
    """Map a bearing in degrees to one of eight compass sectors."""
    if b >= 337.5 or b < 22.5:
        return "N"
    elif b < 67.5:
        return "NE"
    elif b < 112.5:
        return "E"
    elif b < 157.5:
        return "SE"
    elif b < 202.5:
        return "S"
    elif b < 247.5:
        return "SW"
    elif b < 292.5:
        return "W"
    else:
        return "NW"


def geo_destinations(lat, lon, az, dist_km):
    """Element-wise geodesic destinations from (lat, lon) on WGS84.

    az (degrees) and dist_km (km) are arrays of the same shape. Returns
    (lon, lat) arrays of that shape. Matches geopy's destination().
    """
    az = np.asarray(az, dtype=float)
    dist_m = np.asarray(dist_km, dtype=float) * 1000.0
    dest_lon, dest_lat, _ = GEOD.fwd(
        np.full(az.shape, float(lon)),
        np.full(az.shape, float(lat)),
        az,
        dist_m,
    )
    return np.asarray(dest_lon), np.asarray(dest_lat)


def coast_search(coastline, lat, lon, bearings, max_km, buffer_distance, chunk_km=50):
    """Find the first coast hit along each bearing.

    Checks distances 1..max_km km in chunks of chunk_km. A bearing leaves the
    search at its first hit, where the coast distance (in degrees) is at most
    buffer_distance. Returns (found, first_km): a bool array and a float array
    of hit distances in km (0 where nothing was found).
    """
    bearings = np.asarray(bearings, dtype=float)
    n_b = bearings.size
    found = np.zeros(n_b, dtype=bool)
    first_km = np.zeros(n_b, dtype=float)

    for start in range(1, max_km + 1, chunk_km):
        todo = np.flatnonzero(~found)
        if todo.size == 0:
            break
        dk = np.arange(start, min(start + chunk_km, max_km + 1), dtype=float)
        az = np.repeat(bearings[todo], dk.size)
        dd = np.tile(dk, todo.size)
        dlon, dlat = geo_destinations(lat, lon, az, dd)
        dist_to_coast = shapely.distance(
            coastline, shapely.points(dlon, dlat)
        ).reshape(todo.size, dk.size)
        hit = dist_to_coast <= buffer_distance
        got = hit.any(axis=1)
        found[todo[got]] = True
        first_km[todo[got]] = dk[hit[got].argmax(axis=1)]

    return found, first_km
