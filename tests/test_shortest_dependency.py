"""Finite structural graph controls, not course eligibility."""
import unittest
from itertools import product

from boiler_reviews.catalog.ast import AllOf, AnyOf, CourseRef, GradeAtLeast
from boiler_reviews.catalog.graph import PrerequisiteGraph, ShortestDependency


def enumerate_shortest(adjacency, start, target):
    paths = []

    def visit(path):
        if path[-1] == target:
            paths.append(path)
            return
        for nxt in adjacency[path[-1]]:
            if nxt not in path:
                visit(path + (nxt,))

    visit((start,))
    if not paths:
        return None
    length = min(map(len, paths))
    shortest = sorted(p for p in paths if len(p) == length)
    return ShortestDependency(shortest[0], min(2, len(shortest)))


class ShortestDependencyTests(unittest.TestCase):
    def test_diamond_duplicate_relations_and_direct_shortcut(self):
        graph = PrerequisiteGraph({
            "A": AnyOf((CourseRef("C"), CourseRef("B"), GradeAtLeast(CourseRef("B"), "A"))),
            "B": CourseRef("D"), "C": CourseRef("D"),
            "D": CourseRef("A"),
        })
        self.assertEqual(graph.shortest_dependency("A", "D"), ShortestDependency(("A", "B", "D"), 2))
        self.assertEqual(graph.shortest_dependency("A", "B"), ShortestDependency(("A", "B"), 1))
        self.assertEqual(graph.shortest_dependency("A", "A"), ShortestDependency(("A",), 1))
        self.assertIsNone(graph.shortest_dependency("A", "Z"))
        shortcut = PrerequisiteGraph({**graph.expressions, "A": AllOf((CourseRef("B"), CourseRef("D")))})
        self.assertEqual(shortcut.shortest_dependency("A", "D"), ShortestDependency(("A", "D"), 1))

    def test_exhaustive_directed_graphs_against_simple_path_enumeration(self):
        labels = ("A", "B", "C", "D")
        edges = [(a, b) for a, b in product(labels, repeat=2) if a != b]
        for mask in range(1 << len(edges)):
            adjacency = {label: [] for label in labels}
            for index, (a, b) in enumerate(edges):
                if mask & (1 << index):
                    adjacency[a].append(b)
            graph = PrerequisiteGraph({
                label: AllOf(tuple(CourseRef(n) for n in neighbors))
                for label, neighbors in adjacency.items()
            })
            for start, target in product(labels, repeat=2):
                expected = enumerate_shortest(adjacency, start, target)
                self.assertEqual(graph.shortest_dependency(start, target), expected)
                self.assertEqual(graph.dependency_path(start, target), expected.path if expected else None)
