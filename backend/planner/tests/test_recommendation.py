from django.test import SimpleTestCase

from planner.recommendation import RouteScore, explain_choice, format_minutes, rank_routes


def score(route_id, no_travel=0.0, severe=0.0, high=0.0, average=0.0, minutes=600):
    return RouteScore(route_id, no_travel, severe, high, average, minutes)


class RankRoutesTests(SimpleTestCase):
    def assert_best(self, expected, *scores):
        for order in (scores, scores[::-1]):
            self.assertEqual(rank_routes(list(order))[0].route_id, expected)

    def test_no_travel_miles_come_first(self):
        self.assert_best(
            "B", score("A", no_travel=1), score("B", severe=200, high=90, average=3, minutes=900)
        )

    def test_then_severe_miles(self):
        self.assert_best("B", score("A", severe=30), score("B", high=300, average=2, minutes=900))

    def test_then_high_miles(self):
        self.assert_best("B", score("A", high=30), score("B", average=1, minutes=900))

    def test_then_average_risk(self):
        self.assert_best("B", score("A", average=0.4), score("B", average=0.2, minutes=900))

    def test_then_travel_time(self):
        self.assert_best("B", score("A", minutes=601), score("B", minutes=600))


class ExplainChoiceTests(SimpleTestCase):
    def explain(self, *scores):
        return explain_choice(rank_routes(list(scores)))

    def test_slower_choice_is_compared_with_the_fastest_route(self):
        text = self.explain(
            score("A", severe=10, minutes=444),
            score("B", minutes=480),
            score("C", severe=5, minutes=580),
        )
        self.assertEqual(
            text, "0 Severe miles, against 10 on Route A, the fastest. Takes 36 min longer."
        )

    def test_fastest_choice_is_compared_with_the_runner_up(self):
        text = self.explain(score("A", average=0.1), score("B", average=0.4, minutes=700))
        self.assertEqual(
            text,
            "Average risk of 0.10, against 0.40 on Route B, the next best. No route is faster.",
        )

    def test_equal_weather_is_decided_by_time(self):
        text = self.explain(score("A", minutes=600), score("B", minutes=675))
        self.assertEqual(text, "Same weather risk as Route B, and 1 h 15 min quicker.")

    def test_identical_routes(self):
        self.assertIn("Same weather risk and travel time", self.explain(score("A"), score("B")))

    def test_single_route(self):
        self.assertIn("only route", self.explain(score("A")))

    def test_format_minutes(self):
        self.assertEqual(format_minutes(45), "45 min")
        self.assertEqual(format_minutes(120), "2 h")
        self.assertEqual(format_minutes(135), "2 h 15 min")
