"""Functional analytics module for the Habit Tracker application."""

from habit_tracker.analytics.analytics import (
    calculate_completion_rate,
    calculate_streak,
    filter_by_periodicity,
    filter_by_type,
    get_longest_streak_all,
    get_monthly_counts,
    get_struggling_habits,
    pipe,
    summarise_good_vs_bad,
)

__all__ = [
    "calculate_completion_rate",
    "calculate_streak",
    "filter_by_periodicity",
    "filter_by_type",
    "get_longest_streak_all",
    "get_monthly_counts",
    "get_struggling_habits",
    "pipe",
    "summarise_good_vs_bad",
]
