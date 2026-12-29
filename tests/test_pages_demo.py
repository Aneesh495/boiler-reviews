from __future__ import annotations

import pytest

from boiler_reviews.planning.public_demo import CODES, KEYS, capture, fixture
from boiler_reviews.planning.solver import cp_model
from boiler_reviews.planning.validator import validate_plan


def test_public_demo_fixture_is_bounded_and_checks_bad_order():
    req = fixture("baseline")
    assert tuple(c.code for c in req.courses) == CODES
    assert not validate_plan(req, {"AA101": 2, "BB101": 1, "CC101": 3}).valid
    assert validate_plan(req, {"AA101": 1, "BB101": 2, "CC101": 3}).valid


def test_complete_public_demo_captures_exact_native_choices():
    if cp_model is None:
        pytest.skip("Native CP-SAT is unavailable on this interpreter")
    results = {key: capture(key) for key in KEYS}
    assert results["baseline"]["status"] == "optimal"
    assert results["capacity"]["status"] == "infeasible"
    assert results["pin"]["status"] == "infeasible"
    assert results["relax"]["status"] == "optimal"
    assert all(len(case["validation"]) == 64 for case in results.values())
    assert results["relax"]["objective"] > results["baseline"]["objective"]
    assert results["baseline"]["validation"]["1,1,3"]["valid"] is False
