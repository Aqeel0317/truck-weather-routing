from django.test import SimpleTestCase

from planner.risk import (
    Conditions,
    Risk,
    checkpoint_risk,
    heat_value,
    rain_risk,
    snow_risk,
    wind_risk,
)

LIGHT, MEDIUM, HEAVY = 20_000, 35_000, 45_000


class WindRiskTests(SimpleTestCase):
    def test_thresholds_with_a_light_load(self):
        cases = [
            (0, Risk.LOW),
            (24.9, Risk.LOW),
            (25, Risk.MODERATE),
            (34.9, Risk.MODERATE),
            (35, Risk.HIGH),
            (44.9, Risk.HIGH),
            (45, Risk.SEVERE),
            (54.9, Risk.SEVERE),
            (55, Risk.NO_TRAVEL),
            (90, Risk.NO_TRAVEL),
        ]
        for mph, expected in cases:
            with self.subTest(mph=mph):
                self.assertEqual(wind_risk(mph, LIGHT), expected)

    def test_no_travel_at_55_mph_for_any_load(self):
        for load in (0, LIGHT, MEDIUM, HEAVY):
            with self.subTest(load=load):
                self.assertEqual(wind_risk(55, load), Risk.NO_TRAVEL)

    def test_severe_wind_becomes_no_travel_above_30000_lb(self):
        self.assertEqual(wind_risk(45, 30_000), Risk.SEVERE)
        self.assertEqual(wind_risk(45, 30_001), Risk.NO_TRAVEL)
        self.assertEqual(wind_risk(54.9, HEAVY), Risk.NO_TRAVEL)

    def test_high_wind_becomes_severe_above_40000_lb(self):
        self.assertEqual(wind_risk(35, 40_000), Risk.HIGH)
        self.assertEqual(wind_risk(35, 40_001), Risk.SEVERE)
        self.assertEqual(wind_risk(44.9, HEAVY), Risk.SEVERE)

    def test_load_does_not_matter_in_lighter_wind(self):
        self.assertEqual(wind_risk(34.9, HEAVY), Risk.MODERATE)
        self.assertEqual(wind_risk(10, HEAVY), Risk.LOW)


class PrecipitationRiskTests(SimpleTestCase):
    def test_rain_thresholds(self):
        cases = [
            (0, Risk.LOW),
            (0.09, Risk.LOW),
            (0.10, Risk.MODERATE),
            (0.25, Risk.HIGH),
            (0.50, Risk.SEVERE),
            (1.00, Risk.SEVERE),
            (1.01, Risk.NO_TRAVEL),
        ]
        for rate, expected in cases:
            with self.subTest(rate=rate):
                self.assertEqual(rain_risk(rate), expected)

    def test_snow_thresholds(self):
        cases = [
            (0.49, Risk.LOW),
            (0.5, Risk.MODERATE),
            (1.0, Risk.HIGH),
            (2.0, Risk.SEVERE),
            (3.0, Risk.SEVERE),
            (3.01, Risk.NO_TRAVEL),
        ]
        for rate, expected in cases:
            with self.subTest(rate=rate):
                self.assertEqual(snow_risk(rate), expected)


class CheckpointRiskTests(SimpleTestCase):
    def test_uses_the_worst_condition(self):
        self.assertEqual(checkpoint_risk(Conditions(10, 0.3, 0), LIGHT), Risk.HIGH)
        self.assertEqual(checkpoint_risk(Conditions(30, 0.05, 2.5), LIGHT), Risk.SEVERE)
        self.assertEqual(checkpoint_risk(Conditions(10, 0, 0), LIGHT), Risk.LOW)

    def test_load_rule_counts_towards_the_worst_condition(self):
        self.assertEqual(checkpoint_risk(Conditions(48, 0.3, 0), MEDIUM), Risk.NO_TRAVEL)


class HeatValueTests(SimpleTestCase):
    def test_whole_part_is_always_the_risk_level(self):
        for load in (LIGHT, MEDIUM, HEAVY):
            for wind in range(0, 70):
                for rain in (0, 0.099, 0.1, 0.4999, 0.5, 1.0, 1.2):
                    conditions = Conditions(wind + 0.99, rain, 0)
                    with self.subTest(conditions=conditions, load=load):
                        self.assertEqual(
                            int(heat_value(conditions, load)), checkpoint_risk(conditions, load)
                        )

    def test_rises_within_a_level(self):
        self.assertEqual(heat_value(Conditions(30, 0, 0), LIGHT), 1.5)
        self.assertEqual(heat_value(Conditions(0, 0, 0), LIGHT), 0)
