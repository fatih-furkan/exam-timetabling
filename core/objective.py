"""Score hard-valid schedules using the configured soft constraints."""

from collections import defaultdict
from typing import Mapping

from .config import PenaltyWeights
from .models import ExamAssignment, University
from .results import PenaltyBreakdown, PenaltyComponents


def evaluate_schedule(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    weights: PenaltyWeights,
) -> PenaltyBreakdown:
    """Evaluate assigned exams only. Validate hard constraints separately."""
    exams_by_enrollment_group: dict[tuple[int, int], list[tuple[int, int, int, int]]] = defaultdict(list)
    room_split = saturday_exams = 0
    for course_id, assignment in schedule.items():
        course = university.courses_by_id[course_id]
        slot = university.timeslots_by_id[assignment.timeslot_id]
        room_split += (len(assignment.room_ids) - 1) ** 2
        saturday_exams += slot.is_saturday
        exam = (slot.day, slot.start_hour, course_id, course.credits)
        for group in university._enrollment_groups_by_course[course_id]:
            exams_by_enrollment_group[group].append(exam)

    pairs = excess_credits = missing_days = 0
    for (_, student_count), exams in exams_by_enrollment_group.items():
        exams.sort()
        group_pairs = group_excess = group_missing_days = 0
        previous_day = None
        daily_count = daily_credits = 0
        for day, _, _, credits in exams:
            if previous_day is not None:
                required_gap = weights.preparation_days_by_credit[min(6, max(2, credits)) - 2]
                actual_gap = max(0, day - previous_day - 1)
                group_missing_days += max(0, required_gap - actual_gap)
                if day != previous_day:
                    group_excess += max(0, daily_credits - weights.daily_credit_limit)
                    daily_count = daily_credits = 0
            group_pairs += daily_count
            daily_count += 1
            daily_credits += credits
            previous_day = day
        group_excess += max(0, daily_credits - weights.daily_credit_limit)
        pairs += group_pairs * student_count
        excess_credits += group_excess * student_count
        missing_days += group_missing_days * student_count

    return PenaltyBreakdown(
        raw=PenaltyComponents(pairs, excess_credits, missing_days, room_split, saturday_exams),
        weighted=PenaltyComponents(
            pairs * weights.same_day_pairs,
            excess_credits * weights.excess_daily_credits,
            missing_days * weights.missing_preparation_days,
            room_split * weights.squared_room_split,
            saturday_exams * weights.saturday_exams,
        ),
    )
