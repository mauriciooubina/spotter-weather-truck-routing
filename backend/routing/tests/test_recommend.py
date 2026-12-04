from routing.recommend import recommend


def route(no_travel=0, severe=0, high=0, avg=1.0, hours=10.0):
    return {
        "summary": {
            "miles_by_level": {"low": 0, "moderate": 0, "high": high, "severe": severe, "no_travel": no_travel},
            "avg_risk": avg,
        },
        "duration_h": hours,
    }


def test_no_travel_miles_come_first():
    # Route 0 has no Severe at all but some No Travel; route 1 has lots of Severe but no No Travel.
    idx, why = recommend([route(no_travel=5), route(severe=100, high=50)])
    assert idx == 1 and "No Travel" in why


def test_severe_miles_tie_break_goes_to_high():
    idx, why = recommend([route(severe=10, high=5), route(severe=10, high=20)])
    assert idx == 0 and "High miles" in why


def test_severe_decides_before_high():
    idx, _ = recommend([route(severe=20, high=0), route(severe=10, high=300)])
    assert idx == 1


def test_high_tie_goes_to_average_risk():
    idx, why = recommend([route(high=10, avg=1.5), route(high=10, avg=0.9), route(high=10, avg=1.2)])
    assert idx == 1 and "average risk" in why


def test_average_tie_goes_to_duration():
    idx, why = recommend([route(avg=1.0, hours=12), route(avg=1.0, hours=9.5), route(avg=1.0, hours=11)])
    assert idx == 1 and "shortest" in why


def test_full_tie_keeps_first_route():
    idx, _ = recommend([route(), route()])
    assert idx == 0


def test_single_route_and_empty():
    assert recommend([route()])[0] == 0
    import pytest

    with pytest.raises(ValueError):
        recommend([])


def test_clean_route_explanation_mentions_none():
    idx, why = recommend([route(severe=30), route(severe=0, high=10)])
    assert idx == 1 and "no Severe miles" in why
