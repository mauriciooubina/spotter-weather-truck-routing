import pytest

from routing.geo import cumulative_miles, haversine_mi
from routing.risk import Risk
from routing.sampling import sample_checkpoints, summarize_route

# A zig-zag line roughly 160 mi long, constant 50 mph.
COORDS = [(-90.0, 40.0), (-89.0, 40.5), (-88.0, 40.0), (-87.0, 40.6), (-86.0, 40.0)]


def _profile():
    miles = cumulative_miles(COORDS)
    hours = [m / 50 for m in miles]
    return miles, hours


@pytest.mark.parametrize("every", [10, 25, 50])
def test_checkpoints_at_correct_distance_with_increasing_eta(every):
    miles, hours = _profile()
    samples = sample_checkpoints(COORDS, miles, hours, every)
    total = miles[-1]
    assert samples[0].mile == 0 and samples[-1].mile == pytest.approx(total)
    for k, s in enumerate(samples[:-1]):
        assert s.mile == pytest.approx(k * every, abs=0.5)
    etas = [s.duration_h for s in samples]
    assert all(b > a for a, b in zip(etas, etas[1:]))
    assert samples[-1].duration_h == pytest.approx(total / 50)


def test_checkpoint_positions_lie_on_the_route_at_that_mile():
    miles, hours = _profile()
    samples = sample_checkpoints(COORDS, miles, hours, 25)
    # distance along the polyline up to each sample, recomputed independently
    for s in samples[1:-1]:
        i = max(j for j, m in enumerate(miles) if m <= s.mile)
        walked = miles[i] + haversine_mi(COORDS[i], (s.lon, s.lat))
        assert walked == pytest.approx(s.mile, abs=0.5)


def test_rejects_bad_input():
    miles, hours = _profile()
    with pytest.raises(ValueError):
        sample_checkpoints(COORDS, miles, hours, 0)
    with pytest.raises(ValueError):
        sample_checkpoints(COORDS, miles[:-1], hours, 10)


def test_summarize_route_distributes_miles_and_average():
    levels = [Risk.LOW, Risk.HIGH, Risk.SEVERE, Risk.LOW]
    summary = summarize_route([0, 25, 50, 60], levels)
    assert summary["miles_by_level"] == {"low": 25.0, "moderate": 0.0, "high": 25.0, "severe": 10.0, "no_travel": 0.0}
    assert summary["avg_risk"] == pytest.approx((0 + 2 + 3 + 0) / 4)
    assert summary["max_risk"] == "severe"
