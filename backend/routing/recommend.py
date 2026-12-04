"""Route recommendation (no I/O)."""

from __future__ import annotations

CRITERIA = ("No Travel miles", "Severe miles", "High miles", "average risk", "travel time")


def sort_key(route: dict) -> tuple:
    """Lexicographic: No Travel miles, Severe miles, High miles, avg risk, duration."""
    summary = route["summary"]
    miles = summary["miles_by_level"]
    return (miles["no_travel"], miles["severe"], miles["high"], summary["avg_risk"], route["duration_h"])


def _decisive_criterion(best_key: tuple, other_keys: list[tuple]) -> int:
    """First criterion where some rival, tied on all earlier ones, is worse than the winner."""
    for idx in range(len(CRITERIA)):
        if any(other[:idx] == best_key[:idx] and other[idx] > best_key[idx] for other in other_keys):
            return idx
    return len(CRITERIA) - 1  # perfect tie: the first route wins


def recommend(routes: list[dict]) -> tuple[int, str]:
    """Return (index of the best route, human-readable explanation).

    Each route needs `summary` (see `summarize_route`) and `duration_h`.
    Full ties keep the earliest route (OSRM's primary route first).
    """
    if not routes:
        raise ValueError("no routes to recommend from")
    keys = [sort_key(r) for r in routes]
    best = min(range(len(routes)), key=lambda i: (keys[i], i))
    if len(routes) == 1:
        return best, "Only one route was available."

    others = [k for i, k in enumerate(keys) if i != best]
    idx = _decisive_criterion(keys[best], others)
    value = keys[best][idx]
    rivals = ", ".join(f"{o[idx]:.0f} mi" if idx < 3 else (f"{o[idx]:.2f}" if idx == 3 else f"{o[idx]:.1f} h") for o in others)
    if idx < 3:
        what = f"no {CRITERIA[idx]}" if value == 0 else f"the fewest {CRITERIA[idx]} ({value:.0f} mi)"
        reason = f"{what}, versus {rivals} on the alternatives"
    elif idx == 3:
        reason = f"the lowest average risk ({value:.2f}, versus {rivals})"
    else:
        reason = f"the risk profile ties, so the shortest trip wins ({value:.1f} h, versus {rivals})"
    return best, f"Route {best + 1} is recommended: {reason}."
