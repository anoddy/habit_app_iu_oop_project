"""Tests for the functional analytics module."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from habit_tracker.analytics.analytics import (
    calculate_completion_rate,
    calculate_longest_streak,
    calculate_streak,
    filter_by_periodicity,
    filter_by_type,
    get_longest_streak_all,
    get_monthly_counts,
    get_struggling_habits,
    pipe,
    summarise_good_vs_bad,
)
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent


def _utc(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def _habit(hid: int, htype: HabitType = HabitType.GOOD, period: Periodicity = Periodicity.DAILY) -> Habit:
    h = Habit.create("H", htype, period, "Cat", user_id=1)
    h.habit_id = hid
    return h


def _event(hid: int, d: date, count: int = 1) -> HabitEvent:
    return HabitEvent.create(habit_id=hid, count=count, logged_at=_utc(d))


class TestFilterByPeriodicity:
    def test_returns_only_daily(self) -> None:
        habits = [_habit(1, period=Periodicity.DAILY), _habit(2, period=Periodicity.WEEKLY)]
        assert filter_by_periodicity(habits, Periodicity.DAILY) == [habits[0]]

    def test_returns_only_weekly(self) -> None:
        habits = [_habit(1, period=Periodicity.DAILY), _habit(2, period=Periodicity.WEEKLY)]
        assert filter_by_periodicity(habits, Periodicity.WEEKLY) == [habits[1]]

    def test_empty_input(self) -> None:
        assert filter_by_periodicity([], Periodicity.DAILY) == []


class TestFilterByType:
    def test_returns_only_good(self) -> None:
        habits = [_habit(1, HabitType.GOOD), _habit(2, HabitType.BAD)]
        assert filter_by_type(habits, HabitType.GOOD) == [habits[0]]

    def test_returns_only_bad(self) -> None:
        habits = [_habit(1, HabitType.GOOD), _habit(2, HabitType.BAD)]
        assert filter_by_type(habits, HabitType.BAD) == [habits[1]]


class TestCalculateStreak:
    def test_no_events_returns_zero(self) -> None:
        assert calculate_streak([], Periodicity.DAILY) == 0

    def test_single_event_streak_one(self) -> None:
        events = [_event(1, date(2026, 1, 1))]
        assert calculate_streak(events, Periodicity.DAILY) == 1

    def test_consecutive_days_correct_streak(self) -> None:
        events = [_event(1, date(2026, 1, d)) for d in range(1, 6)]
        assert calculate_streak(events, Periodicity.DAILY) == 5

    def test_gap_resets_streak(self) -> None:
        events = [
            _event(1, date(2026, 1, 1)),
            _event(1, date(2026, 1, 2)),
            _event(1, date(2026, 1, 5)),  # gap
            _event(1, date(2026, 1, 6)),
        ]
        assert calculate_streak(events, Periodicity.DAILY) == 2

    def test_weekly_streak_consecutive(self) -> None:
        base = date(2026, 1, 5)
        events = [_event(1, base + timedelta(weeks=w)) for w in range(4)]
        assert calculate_streak(events, Periodicity.WEEKLY) == 4

    def test_weekly_streak_gap(self) -> None:
        events = [
            _event(1, date(2026, 1, 5)),
            _event(1, date(2026, 1, 26)),  # skips a week
        ]
        assert calculate_streak(events, Periodicity.WEEKLY) == 1

    def test_duplicate_dates_count_once(self) -> None:
        events = [_event(1, date(2026, 1, 1)), _event(1, date(2026, 1, 1))]
        assert calculate_streak(events, Periodicity.DAILY) == 1


class TestCalculateLongestStreak:
    def test_no_events(self) -> None:
        assert calculate_longest_streak([], Periodicity.DAILY) == 0

    def test_longest_is_past_run(self) -> None:
        # 5-day run, then gap, then 2-day run
        events = (
            [_event(1, date(2026, 1, d)) for d in range(1, 6)]
            + [_event(1, date(2026, 1, 10)), _event(1, date(2026, 1, 11))]
        )
        assert calculate_longest_streak(events, Periodicity.DAILY) == 5


class TestGetLongestStreakAll:
    def test_returns_best_habit(self) -> None:
        h1 = _habit(1)
        h2 = _habit(2)
        events_by_habit = {
            1: [_event(1, date(2026, 1, d)) for d in range(1, 4)],
            2: [_event(2, date(2026, 1, d)) for d in range(1, 8)],
        }
        name, streak = get_longest_streak_all([h1, h2], events_by_habit)
        assert streak == 7
        assert name == "H"

    def test_empty_habits(self) -> None:
        assert get_longest_streak_all([], {}) == ("", 0)


class TestGetMonthlyCounts:
    def test_groups_by_month(self) -> None:
        habit = _habit(1)
        events = [
            _event(1, date(2026, 1, 5), count=2),
            _event(1, date(2026, 1, 10), count=3),
            _event(1, date(2026, 2, 3), count=1),
        ]
        monthly = get_monthly_counts(habit, events)
        assert monthly == {"2026-01": 5, "2026-02": 1}

    def test_no_events(self) -> None:
        assert get_monthly_counts(_habit(1), []) == {}


class TestSummariseGoodVsBad:
    def test_separates_types(self) -> None:
        g = _habit(1, HabitType.GOOD)
        b = _habit(2, HabitType.BAD)
        events_by_habit = {
            1: [_event(1, date(2026, 1, 1), count=3)],
            2: [_event(2, date(2026, 1, 1), count=2)],
        }
        result = summarise_good_vs_bad([g, b], events_by_habit)
        assert result["good_completions"] == 3
        assert result["bad_occurrences"] == 2

    def test_empty(self) -> None:
        result = summarise_good_vs_bad([], {})
        assert result == {"good_completions": 0, "bad_occurrences": 0}


class TestCalculateCompletionRate:
    def test_perfect_completion(self) -> None:
        habit = _habit(1)
        since = date(2026, 1, 1)
        until = date(2026, 1, 7)
        events = [_event(1, date(2026, 1, d)) for d in range(1, 8)]
        rate = calculate_completion_rate(habit, events, since, until)
        assert rate == 1.0

    def test_half_completion(self) -> None:
        habit = _habit(1)
        since = date(2026, 1, 1)
        until = date(2026, 1, 10)
        events = [_event(1, date(2026, 1, d)) for d in range(1, 6)]
        rate = calculate_completion_rate(habit, events, since, until)
        assert rate == pytest.approx(0.5)

    def test_no_events(self) -> None:
        habit = _habit(1)
        since = date(2026, 1, 1)
        until = date(2026, 1, 7)
        rate = calculate_completion_rate(habit, [], since, until)
        assert rate == 0.0

    def test_invalid_date_range(self) -> None:
        habit = _habit(1)
        rate = calculate_completion_rate(habit, [], date(2026, 1, 10), date(2026, 1, 1))
        assert rate == 0.0


class TestGetStrugglingHabits:
    def test_identifies_low_rate_habits(self) -> None:
        since = date(2026, 1, 1)
        until = date(2026, 1, 28)
        h_good = _habit(1)
        h_bad = _habit(2)
        events_by_habit: dict = {
            1: [_event(1, date(2026, 1, d)) for d in range(1, 29)],  # 100%
            2: [_event(2, date(2026, 1, 1))],  # very low
        }
        struggling = get_struggling_habits([h_good, h_bad], events_by_habit, since, until)
        assert any(h.habit_id == 2 for h, _ in struggling)
        assert all(h.habit_id != 1 for h, _ in struggling)


class TestPipe:
    def test_pipes_two_functions(self) -> None:
        double = lambda x: x * 2  # noqa: E731
        add_one = lambda x: x + 1  # noqa: E731
        fn = pipe(double, add_one)
        assert fn(3) == 7

    def test_single_function(self) -> None:
        fn = pipe(lambda x: x + 10)
        assert fn(5) == 15
