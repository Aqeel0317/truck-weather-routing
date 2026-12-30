"""Ranks routes and explains the choice in one line."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteScore:
    """The figures a route is judged on, rounded the same way the driver sees them."""

    route_id: str
    no_travel_miles: float
    severe_miles: float
    high_miles: float
    average_risk: float
    travel_minutes: int

    @property
    def rank_key(self) -> tuple[float, ...]:
        return (
            self.no_travel_miles,
            self.severe_miles,
            self.high_miles,
            self.average_risk,
            self.travel_minutes,
        )


def rank_routes(scores: list[RouteScore]) -> list[RouteScore]:
    return sorted(scores, key=lambda score: score.rank_key)


def explain_choice(ranked: list[RouteScore]) -> str:
    """Say what decided it, against the fastest route or, if that one won, the runner-up."""
    best = ranked[0]
    if len(ranked) == 1:
        return "This is the only route found between these places."

    fastest = min(ranked, key=lambda score: score.travel_minutes)
    if best.travel_minutes > fastest.travel_minutes:
        extra = format_minutes(best.travel_minutes - fastest.travel_minutes)
        difference = _weather_difference(best, fastest)
        return f"{difference} on Route {fastest.route_id}, the fastest. Takes {extra} longer."

    second = ranked[1]
    if difference := _weather_difference(best, second):
        return f"{difference} on Route {second.route_id}, the next best. No route is faster."
    saved = second.travel_minutes - best.travel_minutes
    if not saved:
        return f"Same weather risk and travel time as Route {second.route_id}."
    return f"Same weather risk as Route {second.route_id}, and {format_minutes(saved)} quicker."


def _weather_difference(best: RouteScore, other: RouteScore) -> str | None:
    """The first weather criterion, in order of importance, on which two routes differ."""
    for label, ours, theirs in (
        ("No Travel miles", best.no_travel_miles, other.no_travel_miles),
        ("Severe miles", best.severe_miles, other.severe_miles),
        ("High risk miles", best.high_miles, other.high_miles),
    ):
        if ours != theirs:
            return f"{ours:g} {label}, against {theirs:g}"
    if best.average_risk != other.average_risk:
        return f"Average risk of {best.average_risk:.2f}, against {other.average_risk:.2f}"
    return None


def format_minutes(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if not hours:
        return f"{rest} min"
    return f"{hours} h {rest} min" if rest else f"{hours} h"
