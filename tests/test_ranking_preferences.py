"""Pure ranking preference contract and HTTP integration controls."""
import math
import unittest

from boiler_reviews.common.errors import ValidationError
from boiler_reviews.reviews.ranking import CourseCandidate, RankingPreferences, rank_courses


class PreferenceContractTests(unittest.TestCase):
    def test_reject_invalid_direct_values(self):
        for field in ("workload_tolerance_hours", "evidence_weight", "workload_weight",
                      "degree_progress_weight", "preference_weight"):
            for value in (-1.0, math.nan, math.inf, -math.inf):
                with self.subTest(field=field, value=value), self.assertRaises(ValidationError):
                    RankingPreferences(**{field: value})

    def test_reject_invalid_and_overflowing_query(self):
        for query in ({"workload_weight": "oops"}, {"evidence_weight": "NaN"},
                      {"evidence_weight": "1e308", "workload_weight": "1e308"}):
            with self.subTest(query=query), self.assertRaises(ValidationError):
                RankingPreferences.from_query(query)

    def test_zero_and_positive_preferences_remain_usable(self):
        preferences = RankingPreferences.from_query({"workload_tolerance_hours": "0", "evidence_weight": "0"})
        self.assertEqual(preferences.workload_tolerance_hours, 0.0)
        self.assertEqual(preferences.evidence_weight, 0.0)
        self.assertEqual(preferences.preference_weight, 0.25)
        course = CourseCandidate("a", "CS101", "Foundations", True, 4.0, 12, 0.0, .5, .5)
        score = rank_courses([course], preferences)[0].score
        self.assertIsNotNone(score)
        self.assertTrue(math.isfinite(score))


def test_ranking_route_returns_validation_error_for_invalid_query(client):
    for field, value in (("evidence_weight", "NaN"), ("workload_weight", "bad"),
                         ("workload_tolerance_hours", "-1"), ("preference_weight", "inf")):
        response = client.get("/api/v1/rankings", query_string={field: value})
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "ValidationError"
        assert field in response.get_json()["error"]["fields"]


if __name__ == "__main__":
    unittest.main()
