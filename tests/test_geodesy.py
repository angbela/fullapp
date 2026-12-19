import numpy as np
import pytest
from geopy.distance import geodesic
from shapely.geometry import LineString

from fullapp.geodesy import bearing_to_sector, coast_search, geo_destinations


@pytest.mark.parametrize(
    "bearing, sector",
    [
        (0, "N"),
        (359.9, "N"),
        (22.4, "N"),
        (22.5, "NE"),
        (90, "E"),
        (135, "SE"),
        (180, "S"),
        (225, "SW"),
        (270, "W"),
        (300, "NW"),
        (337.4, "NW"),
        (337.5, "N"),
    ],
)
def test_bearing_to_sector(bearing, sector):
    assert bearing_to_sector(bearing) == sector


def test_geo_destinations_matches_geopy():
    lat, lon = -2.375, 133.3125
    bearings = [0.0, 45.0, 133.0, 271.5]
    dists = [1.0, 250.0, 1500.0]

    az = np.repeat(bearings, len(dists))
    dk = np.tile(dists, len(bearings))
    dest_lon, dest_lat = geo_destinations(lat, lon, az, dk)

    for k, (b, d) in enumerate(zip(az, dk)):
        ref = geodesic(kilometers=d).destination((lat, lon), b)
        assert dest_lat[k] == pytest.approx(ref.latitude, abs=1e-7)
        assert dest_lon[k] == pytest.approx(ref.longitude, abs=1e-7)


def test_geo_destinations_equator_degree():
    # One degree of longitude at the equator is about 111.32 km on WGS84.
    dest_lon, dest_lat = geo_destinations(0.0, 0.0, [90.0], [111.32])
    assert dest_lat[0] == pytest.approx(0.0, abs=1e-6)
    assert dest_lon[0] == pytest.approx(1.0, abs=1e-3)


# Synthetic coastline: a north-south line at lon = 1. From the origin (0, 0),
# the eastward bearing reaches it near 111 km (distance 1 - lon <= 0.005 deg
# first holds at lon 0.995, which is about 110.76 km, so the first whole km is 111).
COAST = LineString([(1.0, -10.0), (1.0, 10.0)])


def test_coast_search_hit_and_miss():
    found, first_km = coast_search(
        COAST, 0.0, 0.0, [90.0, 0.0, 180.0], max_km=300, buffer_distance=0.005
    )
    assert found.tolist() == [True, False, False]
    assert first_km[0] == 111


@pytest.mark.parametrize("chunk_km", [1, 7, 50, 500])
def test_coast_search_independent_of_chunk_size(chunk_km):
    # The hit at 111 km falls in a later chunk for small chunks; the answer must not change.
    found, first_km = coast_search(
        COAST, 0.0, 0.0, [90.0], max_km=120, buffer_distance=0.005, chunk_km=chunk_km
    )
    assert found[0]
    assert first_km[0] == 111


def test_coast_search_respects_max_km():
    # The hit needs 111 km, so a 100 km limit should find nothing.
    found, first_km = coast_search(
        COAST, 0.0, 0.0, [90.0], max_km=100, buffer_distance=0.005
    )
    assert not found[0]
    assert first_km[0] == 0
