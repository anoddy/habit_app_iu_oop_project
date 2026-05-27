"""Reminder and nudge service for the Habit Tracker."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import List

from habit_tracker.analytics.analytics import calculate_streak
from habit_tracker.models.habit import Habit, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.storage.base import AbstractStorage

logger = logging.getLogger(__name__)


class ReminderService:
    """Generates contextual reminder messages for the user's habits.

    Reminder messages are returned as strings so that the UI layer can
    display them however it likes (Rich panel, plain print, etc.).

    Args:
        storage: Concrete storage implementation injected at construction.
        user_id: The ID of the currently authenticated user.
    """

    def __init__(self, storage: AbstractStorage, user_id: int) -> None:
        self._storage = storage
        self._user_id = user_id

    def get_daily_reminders(self) -> List[str]:
        """Return reminder messages for habits not yet done today.

        Returns:
            List of reminder message strings (empty if all habits are done).
        """
        today = date.today()
        habits = self._storage.get_habits_by_user(self._user_id)
        reminders: List[str] = []

        for habit in habits:
            if habit.periodicity != Periodicity.DAILY:
                continue
            events = self._storage.get_events_by_habit(habit.habit_id or 0)
            done_today = any(e.logged_at.date() == today for e in events)
            if not done_today:
                reminders.append(
                    f"Don't forget: '{habit.name}' hasn't been logged today!"
                )

        logger.debug("Generated %d daily reminders for user %s", len(reminders), self._user_id)
        return reminders

    def get_missed_habits(self) -> List[str]:
        """Return nudge messages for habits missed in the last period.

        Returns:
            List of nudge message strings.
        """
        today = date.today()
        yesterday = today - timedelta(days=1)
        last_week_start = today - timedelta(days=7)

        habits = self._storage.get_habits_by_user(self._user_id)
        nudges: List[str] = []

        for habit in habits:
            events = self._storage.get_events_by_habit(habit.habit_id or 0)
            if habit.periodicity == Periodicity.DAILY:
                missed = not any(e.logged_at.date() == yesterday for e in events)
                if missed:
                    nudges.append(
                        f"You missed '{habit.name}' yesterday — keep going!"
                    )
            else:
                week_num = today.isocalendar()[1]
                last_week_num = last_week_start.isocalendar()[1]
                missed = not any(
                    e.logged_at.isocalendar()[1] == last_week_num for e in events
                )
                if missed:
                    nudges.append(
                        f"You missed '{habit.name}' last week — try again this week!"
                    )

        return nudges

    def get_streak_celebrations(self) -> List[str]:
        """Return celebration messages for habits on a notable streak.

        Milestones are 3, 7, 14, 21, and 30 periods.

        Returns:
            List of celebration message strings.
        """
        milestones = {3, 7, 14, 21, 30}
        habits = self._storage.get_habits_by_user(self._user_id)
        celebrations: List[str] = []

        for habit in habits:
            events = self._storage.get_events_by_habit(habit.habit_id or 0)
            streak = calculate_streak(events, habit.periodicity)
            if streak in milestones:
                unit = "days" if habit.periodicity == Periodicity.DAILY else "weeks"
                celebrations.append(
                    f"Amazing! You've kept up '{habit.name}' for {streak} {unit} in a row!"
                )

        return celebrations
