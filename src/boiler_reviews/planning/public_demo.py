"""Bounded, invented course-planning lab for the public Pages replay."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from itertools import product
from pathlib import Path

from boiler_reviews.catalog.parser import parse_prerequisites
from boiler_reviews.planning.model import CourseSpec, PlanRequest, RequirementGroup, TermSpec
from boiler_reviews.planning.oracle import enumerate_optimum, objective_value
from boiler_reviews.planning.validator import validate_plan

CODES = ("AA101", "BB101", "CC101")
KEYS = ("baseline", "capacity", "pin", "relax")


def fixture(key: str) -> PlanRequest:
    """No institution, student, review or enrollment data enters this fixture."""
    if key not in KEYS:
        raise ValueError("Unknown synthetic scenario")
    request = PlanRequest(
        courses=(
            CourseSpec("AA101", 3000, frozenset({1, 2}), workload_hours=3,
                       requirement_groups=frozenset({"core"})),
            CourseSpec("BB101", 3000, frozenset({2, 3}),
                       prerequisites=parse_prerequisites("AA101").ast,
                       workload_hours=4, requirement_groups=frozenset({"core"})),
            CourseSpec("CC101", 3000, frozenset({1, 2, 3}), workload_hours=2,
                       requirement_groups=frozenset({"core"})),
        ),
        terms=(TermSpec("Term 1", 1, 0, 3), TermSpec("Term 2", 2, 0, 3), TermSpec("Term 3", 3, 0, 3)),
        requirements=(RequirementGroup("core", "Synthetic core", frozenset(CODES),
                                       min_courses=3, min_credits=9),),
        objective="earliest_completion",
        time_limit_seconds=5,
    )
    if key == "capacity":
        return replace(request, terms=(replace(request.terms[0], max_credits=2), *request.terms[1:]))
    if key == "pin":
        return replace(request, pinned={"BB101": 1})
    if key == "relax":
        return replace(request, terms=(replace(request.terms[0], max_credits=6), *request.terms[1:]))
    return request


def capture(key: str) -> dict:
    from boiler_reviews.planning.solver import cp_model, solve

    request = fixture(key)
    if cp_model is None:
        raise RuntimeError("Native CP-SAT is required for the public solver receipt")
    result = solve(request)[0]
    oracle = enumerate_optimum(request)
    assert not oracle.truncated
    assert result.status in {"optimal", "infeasible"}
    assert result.feasible is oracle.feasible
    assert result.objective_value == oracle.objective_value
    if result.feasible:
        assert validate_plan(request, result.assignment).valid
    validation = {}
    for terms in product(range(4), repeat=len(CODES)):
        assignment = dict(zip(CODES, terms, strict=True))
        checked = validate_plan(request, assignment)
        validation[",".join(str(term) for term in terms)] = {
            "valid": checked.valid,
            "violations": list(checked.violations),
            "objective": objective_value(request, assignment) if checked.valid else None,
        }
    assert len(validation) == 64
    if result.feasible:
        valid = [row["objective"] for row in validation.values() if row["valid"]]
        assert max(valid) == result.objective_value
    else:
        assert not any(row["valid"] for row in validation.values())
    return {
        "key": key,
        "terms": [{"index": t.index, "name": t.id, "max_credits": t.max_credits} for t in request.terms],
        "courses": [{"code": c.code, "credits": c.credit_units // 1000,
                     "available_terms": sorted(c.available_terms)} for c in request.courses],
        "prerequisite": "AA101 before BB101",
        "pinned": request.pinned,
        "status": result.status,
        "assignment": result.assignment,
        "objective": result.objective_value,
        "oracle_checked": oracle.checked_assignments,
        "oracle_objective": oracle.objective_value,
        "validation": validation,
    }


def main() -> None:
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    Path(sys.argv[1]).write_text(
        json.dumps({"source": source, "engine": "native CP-SAT and independent validator/oracle",
                    "cases": [capture(key) for key in KEYS]}, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
