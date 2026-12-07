"""Construct the weighted conflict graph from individual enrollments."""

from collections import Counter
from itertools import combinations
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from .models import Student


def build_conflict_graph(
    course_ids: Iterable[int], students: Iterable["Student"]
) -> tuple[dict[int, frozenset[int]], dict[tuple[int, int], int]]:
    neighbors: dict[int, set[int]] = {course_id: set() for course_id in course_ids}
    weights: Counter[tuple[int, int]] = Counter()
    for student in students:
        for left, right in combinations(sorted(student.course_ids), 2):
            weights[left, right] += 1
            neighbors[left].add(right)
            neighbors[right].add(left)
    return {course_id: frozenset(ids) for course_id, ids in neighbors.items()}, dict(weights)
