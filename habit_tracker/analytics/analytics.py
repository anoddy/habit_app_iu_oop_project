"""Pure functional analytics for habit data.

All functions in this module are **pure**: they produce the same output for
the same inputs and have no side effects.  Higher-order helpers enable
composable data-transformation pipelines.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from functools import reduce
from typing import Callable, Dict, List, Sequence, Tuple, TypeVar

from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent

T = TypeVar("T")
U = TypeVar("U")

# ---------------------------------------------------------------------------
# Pipeline utilities
# ---------------------------------------------------------------------------


def pipe(*funcs: Callable[..., object]) -> Callable[..., object]:
    """Compose an ordered sequence of single-argument functions left-to-right.

    ``pipe(f, g, h)(x)`` is equivalent to ``h(g(f(x)))``.

    Args:
        *funcs: Functions to compose.  Each must accept the output of the
                previous function as its sole argument.

    Returns:
        A single callable that threads its argument through each function.

    Example::

        double_then_str = pipe(lambda x: x * 2, str)
        assert double_then_str(3) == "6"
    """
    return reduce(lambda f, g: lambda x: g(f(x)), funcs)


# ---------------------------------------------------------------------------
# Filtering helpers
# ---------------------------------------------------------------------------


def filter_by_periodicity(habits: Sequence[Habit], periodicity: Periodicity) -> List[Habit]:
    """Return only habits with the given periodicity.

    Args:
        habits: Collection of habits to filter.
        periodicity: The desired Periodicity value.

    Returns:
        A new list containing only matching habits.
    """
    return list(filter(lambda h: h.periodicity == periodicity, habits))


def filter_by_type(habits: Sequence[Habit], habit_type: HabitType) -> List[Habit]:
    """Return only habits of the given type (GOOD or BAD).

    Args:
        habits: Collection of habits to filter.
        habit_type: The desired HabitType value.

    Returns:
        A new list containing only matching habits.
    """
    return list(filter(lambda h: h.habit_type == habit_type, habits))


# ---------------------------------------------------------------------------
# Streak calculation
# ---------------------------------------------------------------------------


def _event_dates(events: Sequence[HabitEvent]) -> List[date]:
    """Extract sorted, deduplicated completion dates from events.

    Args:
        events: Sequence of HabitEvent instances.

    Returns:
        Sorted list of unique dates (UTC).
    """
    return sorted({e.logged_at.date() for e in events})


def _iso_weeks(events: Sequence[HabitEvent]) -> List[Tuple[int, int]]:
    """Extract sorted, deduplicated ISO year-week pairs from events.

    Args:
        events: Sequence of HabitEvent instances.

    Returns:
        Sorted list of (iso_year, iso_week) tuples.
    """
    weeks = {(e.logged_at.isocalendar()[0], e.logged_at.isocalendar()[1]) for e in events}
    return sorted(weeks)


def calculate_streak(events: Sequence[HabitEvent], periodicity: Periodicity) -> int:
    """Calculate the current streak for a single habit.

    A *streak* counts how many consecutive periods (days for daily habits,
    weeks for weekly habits) ending today (or the most-recent logged period)
    the user has completed the habit without a gap.

    Args:
        events: All HabitEvent instances for this habit.
        periodicity: DAILY or WEEKLY.

    Returns:
        The current consecutive-period streak length (0 if no events).
    """
    if not events:
        return 0

    if periodicity == Periodicity.DAILY:
        return _calculate_daily_streak(_event_dates(events))
    return _calculate_weekly_streak(_iso_weeks(events))


def _calculate_daily_streak(sorted_dates: List[date]) -> int:
    """Count the longest *ending* run of consecutive calendar days.

    Args:
        sorted_dates: Sorted, deduplicated list of completion dates.

    Returns:
        Length of the most recent consecutive run.
    """
    if not sorted_dates:
        return 0

    streak = 1
    for i in range(len(sorted_dates) - 1, 0, -1):
        if (sorted_dates[i] - sorted_dates[i - 1]).days == 1:
            streak += 1
        else:
            break
    return streak


def _calculate_weekly_streak(sorted_weeks: List[Tuple[int, int]]) -> int:
    """Count the longest *ending* run of consecutive ISO weeks.

    Args:
        sorted_weeks: Sorted, deduplicated list of (iso_year, iso_week) tuples.

    Returns:
        Length of the most recent consecutive run.
    """
    if not sorted_weeks:
        return 0

    def _to_abs_week(yw: Tuple[int, int]) -> int:
        year, week = yw
        return year * 53 + week

    streak = 1
    for i in range(len(sorted_weeks) - 1, 0, -1):
        if _to_abs_week(sorted_weeks[i]) - _to_abs_week(sorted_weeks[i - 1]) == 1:
            streak += 1
        else:
            break
    return streak


def calculate_longest_streak(events: Sequence[HabitEvent], periodicity: Periodicity) -> int:
    """Calculate the all-time longest streak for a single habit.

    Args:
        events: All HabitEvent instances for this habit.
        periodicity: DAILY or WEEKLY.

    Returns:
        The maximum consecutive-period streak ever achieved.
    """
    if not events:
        return 0

    if periodicity == Periodicity.DAILY:
        return _longest_daily_streak(_event_dates(events))
    return _longest_weekly_streak(_iso_weeks(events))


def _longest_daily_streak(sorted_dates: List[date]) -> int:
    if not sorted_dates:
        return 0

    best = current = 1
    for i in range(1, len(sorted_dates)):
        if (sorted_dates[i] - sorted_dates[i - 1]).days == 1:
            current += 1
            best = max(best, current)
        else:
            current = 1
    return best


def _longest_weekly_streak(sorted_weeks: List[Tuple[int, int]]) -> int:
    if not sorted_weeks:
        return 0

    def _to_abs_week(yw: Tuple[int, int]) -> int:
        year, week = yw
        return year * 53 + week

    best = current = 1
    for i in range(1, len(sorted_weeks)):
        if _to_abs_week(sorted_weeks[i]) - _to_abs_week(sorted_weeks[i - 1]) == 1:
            current += 1
            best = max(best, current)
        else:
            current = 1
    return best


def get_longest_streak_all(
    habits: Sequence[Habit],
    events_by_habit: Dict[int, List[HabitEvent]],
) -> Tuple[str, int]:
    """Find the habit with the all-time longest streak across all habits.

    Args:
        habits: All active habits to consider.
        events_by_habit: Mapping of habit_id → list of HabitEvents.

    Returns:
        Tuple of (habit_name, max_streak_length).  Returns ("", 0) when
        there are no habits or no events.
    """
    if not habits:
        return ("", 0)

    def _streak_for(habit: Habit) -> int:
        return calculate_longest_streak(
            events_by_habit.get(habit.habit_id or 0, []),
            habit.periodicity,
        )

    best_habit = max(habits, key=_streak_for)
    return (best_habit.name, _streak_for(best_habit))


# ---------------------------------------------------------------------------
# Monthly counts
# ---------------------------------------------------------------------------


def get_monthly_counts(
    habit: Habit,
    events: Sequence[HabitEvent],
) -> Dict[str, int]:
    """Aggregate event counts by calendar month (YYYY-MM).

    Args:
        habit: The habit whose events are being summarised.
        events: All HabitEvent instances for this habit.

    Returns:
        Mapping of ``"YYYY-MM"`` strings to total count logged that month.
    """
    monthly: Dict[str, int] = defaultdict(int)
    for event in events:
        key = event.logged_at.strftime("%Y-%m")
        monthly[key] += event.count
    return dict(sorted(monthly.items()))


# ---------------------------------------------------------------------------
# Good vs bad summary
# ---------------------------------------------------------------------------


def summarise_good_vs_bad(
    habits: Sequence[Habit],
    events_by_habit: Dict[int, List[HabitEvent]],
) -> Dict[str, int]:
    """Count total event completions split by habit type.

    Args:
        habits: All active habits.
        events_by_habit: Mapping of habit_id → list of HabitEvents.

    Returns:
        Dict with keys ``"good_completions"`` and ``"bad_occurrences"``.
    """
    def _total_count(evs: List[HabitEvent]) -> int:
        return sum(e.count for e in evs)

    good_total = sum(
        _total_count(events_by_habit.get(h.habit_id or 0, []))
        for h in habits
        if h.habit_type == HabitType.GOOD
    )
    bad_total = sum(
        _total_count(events_by_habit.get(h.habit_id or 0, []))
        for h in habits
        if h.habit_type == HabitType.BAD
    )
    return {"good_completions": good_total, "bad_occurrences": bad_total}


# ---------------------------------------------------------------------------
# Completion rate
# ---------------------------------------------------------------------------


def calculate_completion_rate(
    habit: Habit,
    events: Sequence[HabitEvent],
    since: date,
    until: date,
) -> float:
    """Calculate what fraction of expected periods the habit was completed.

    Args:
        habit: The habit to evaluate.
        events: All HabitEvent instances for this habit.
        since: Start date of the evaluation window (inclusive, UTC date).
        until: End date of the evaluation window (inclusive, UTC date).

    Returns:
        Completion rate in [0.0, 1.0].  Returns 0.0 if no periods expected.
    """
    if since > until:
        return 0.0

    if habit.periodicity == Periodicity.DAILY:
        total_periods = (until - since).days + 1
        completed_dates = {e.logged_at.date() for e in events if since <= e.logged_at.date() <= until}
        completed = len(completed_dates)
    else:
        since_week = since.isocalendar()[:2]
        until_week = until.isocalendar()[:2]
        completed_weeks = {
            e.logged_at.isocalendar()[:2]
            for e in events
            if since_week <= e.logged_at.isocalendar()[:2] <= until_week
        }

        def _week_count(start: date, end: date) -> int:
            delta = end - start
            return delta.days // 7 + 1

        total_periods = _week_count(since, until)
        completed = len(completed_weeks)

    if total_periods == 0:
        return 0.0
    return min(1.0, completed / total_periods)


# ---------------------------------------------------------------------------
# Struggling habits
# ---------------------------------------------------------------------------


def get_struggling_habits(
    habits: Sequence[Habit],
    events_by_habit: Dict[int, List[HabitEvent]],
    since: date,
    until: date,
    threshold: float = 0.5,
) -> List[Tuple[Habit, float]]:
    """Return habits whose completion rate is below *threshold*.

    Args:
        habits: All active habits to evaluate.
        events_by_habit: Mapping of habit_id → list of HabitEvents.
        since: Start date for the evaluation window.
        until: End date for the evaluation window.
        threshold: Completion rate (0–1) below which a habit is flagged.

    Returns:
        List of (Habit, rate) tuples for struggling habits, sorted ascending
        by completion rate.
    """
    def _rate(h: Habit) -> float:
        return calculate_completion_rate(
            h, events_by_habit.get(h.habit_id or 0, []), since, until
        )

    struggling = [(h, _rate(h)) for h in habits if _rate(h) < threshold]
    return sorted(struggling, key=lambda x: x[1])
