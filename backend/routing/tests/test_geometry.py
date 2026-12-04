import pytest

from routing.alternatives import detour_waypoints, is_distinct, overlap_ratio
from routing.geo import haversine_mi, simplify
from routing.heatmap import build_grid

LINE = [(-90 + i * 0.1, 40.0) for i in range(60)]  # ~5.9 degrees of longitude, ~300 mi
PARALLEL = [(x, y + 1.0) for x, y in LINE]  # ~69 mi north


def test_overlap_ratio_identical_and_far():
    assert overlap_ratio(LINE, LINE) == 1.0
    assert overlap_ratio(PARALLEL, LINE) == 0.0


def test_is_distinct_uses_90_percent_threshold():
    mostly_same = LINE[:55] + [(x, y + 1) for x, y in LINE[55:]]  # ~92 % shared
    assert not is_distinct(mostly_same, [LINE])
    assert is_distinct(PARALLEL, [LINE])


def test_detour_waypoints_are_offset_from_the_midpoint():
    origin, dest = (-90.0, 40.0), (-84.0, 40.0)
    points = detour_waypoints(origin, dest)
    assert len(points) == 4
    dist = haversine_mi(origin, dest)
    mid_lat = 40.0
    offsets = sorted(abs(p[1] - mid_lat) * 69 for p in points)
    assert offsets[0] == pytest.approx(dist * 0.08, rel=0.1)
    assert offsets[-1] == pytest.approx(dist * 0.16, rel=0.1)
    north = sum(1 for p in points if p[1] > mid_lat)
    assert north == 2  # one detour on each side


def test_simplify_keeps_shape_and_endpoints():
    wiggle = [(i * 0.001, 0.0001 * (i % 2)) for i in range(1000)]
    out = simplify(wiggle, 0.002)
    assert out[0] == wiggle[0] and out[-1] == wiggle[-1]
    assert len(out) < 10
    corner = [(0, 0), (1, 0), (1, 1)]
    assert simplify(corner, 0.01) == corner


def test_heatmap_grid_covers_buffer_and_respects_cap():
    grid = build_grid([LINE], max_points=300)
    lats = [p[1] for p in grid]
    assert max(lats) - 40.0 == pytest.approx(15 / 69, abs=0.05)  # +15 mi buffer
    assert 40.0 - min(lats) == pytest.approx(15 / 69, abs=0.05)
    assert len(grid) <= 300
    assert len(build_grid([LINE, PARALLEL], max_points=40)) <= 40
