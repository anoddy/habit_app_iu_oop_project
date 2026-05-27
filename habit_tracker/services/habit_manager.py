"""Habit management service — coordinates habit CRUD and event logging."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from habit_tracker.analytics.analytics import (
    calculate_completion_rate,
    calculate_longest_streak,
    calculate_streak,
    get_longest_streak_all,
    get_monthly_counts,
    get_struggling_habits,
    summarise_good_vs_bad,
)
from habit_tracker.exceptions import HabitAlreadyExistsError, HabitNotFoundError
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.storage.base import AbstractStorage

logger = logging.getLogger(__name__)


class HabitManager:
    """Orchestrates all habit-related operations for a single logged-in user.

    All mutations are scoped to *user_id*, ensuring users can only access
    their own data.

    Args:
        storage: Concrete storage implementation injected at construction.
        user_id: The ID of the currently authenticated user.
    """

    def __init__(self, storage: AbstractStorage, user_id: int) -> None:
        self._storage = storage
        self._user_id = user_id

    # --- habit CRUD -------------------------------------------------------

    def create_habit(
        self,
        name: str,
        habit_type: HabitType,
        periodicity: Periodicity,
        category: str,
        target_count: int = 1,
    ) -> Habit:
        """Create and persist a new habit for the current user.

        Args:
            name: Habit name.
            habit_type: GOOD or BAD.
            periodicity: DAILY or WEEKLY.
            category: Organisational category.
            target_count: Expected completions per period.

        Returns:
            The newly persisted Habit.

        Raises:
            HabitAlreadyExistsError: If a habit with the same name already
                exists for this user.
        """
        existing = [
            h for h in self._storage.get_habits_by_user(self._user_id)
            if h.name.lower() == name.strip().lower()
        ]
        if existing:
            raise HabitAlreadyExistsError(
                f"You already have a habit named '{name}'."
            )

        habit = Habit.create(
            name=name,
            habit_type=habit_type,
            periodicity=periodicity,
            category=category,
            user_id=self._user_id,
            target_count=target_count,
        )
        created = self._storage.create_habit(habit)
        logger.info("Created habit '%s' for user %s", name, self._user_id)
        return created

    def edit_habit(
        self,
        habit_id: int,
        name: Optional[str] = None,
        habit_type: Optional[HabitType] = None,
        periodicity: Optional[Periodicity] = None,
        category: Optional[str] = None,
        target_count: Optional[int] = None,
    ) -> Habit:
        """Update one or more fields of an existing habit.

        Only fields provided (not None) are changed; others are left as-is.

        Args:
            habit_id: The habit's primary key.
            name: New name (must be unique for this user).
            habit_type: New HabitType value.
            periodicity: New Periodicity value.
            category: New category string.
            target_count: New target completions per period.

        Returns:
            The updated Habit.

        Raises:
            HabitNotFoundError: If the habit does not exist or belongs to
                another user.
            HabitAlreadyExistsError: If *name* conflicts with another habit.
        """
        habit = self.get_habit(habit_id)

        if name is not None:
            new_name = name.strip()
            conflicts = [
                h for h in self._storage.get_habits_by_user(self._user_id)
                if h.name.lower() == new_name.lower() and h.habit_id != habit_id
            ]
            if conflicts:
                raise HabitAlreadyExistsError(
                    f"You already have a habit named '{new_name}'."
                )
            habit.name = new_name

        if habit_type is not None:
            habit.habit_type = habit_type
        if periodicity is not None:
            habit.periodicity = periodicity
        if category is not None:
            habit.category = category.strip()
        if target_count is not None:
            habit.target_count = max(1, target_count)

        updated = self._storage.update_habit(habit)
        logger.info("Edited habit id=%s for user %s", habit_id, self._user_id)
        return updated

    def get_habits(self) -> List[Habit]:
        """Return all active habits for the current user.

        Returns:
            List of active Habit instances.
        """
        return self._storage.get_habits_by_user(self._user_id)

    def get_habit(self, habit_id: int) -> Habit:
        """Return a single habit owned by the current user.

        Args:
            habit_id: The habit's primary key.

        Returns:
            The matching Habit.

        Raises:
            HabitNotFoundError: If the habit does not exist or belongs to
                another user.
        """
        habit = self._storage.get_habit_by_id(habit_id, self._user_id)
        if habit is None:
            raise HabitNotFoundError(f"Habit with id={habit_id} not found.")
        return habit

    def delete_habit(self, habit_id: int) -> None:
        """Soft-delete a habit owned by the current user.

        Args:
            habit_id: The habit's primary key.

        Raises:
            HabitNotFoundError: If the habit does not exist or belongs to
                another user.
        """
        self.get_habit(habit_id)
        self._storage.delete_habit(habit_id, self._user_id)
        logger.info("Deleted habit id=%s for user %s", habit_id, self._user_id)

    # --- event logging ----------------------------------------------------

    def check_off(
        self,
        habit_id: int,
        count: int = 1,
        note: str = "",
        logged_at: Optional[datetime] = None,
    ) -> HabitEvent:
        """Mark a habit as completed (or log an occurrence for bad habits).

        Args:
            habit_id: The habit's primary key.
            count: Number of occurrences to log.
            note: Optional textual annotation.
            logged_at: UTC timestamp; defaults to now.

        Returns:
            The persisted HabitEvent.

        Raises:
            HabitNotFoundError: If the habit does not exist or belongs to
                another user.
        """
        self.get_habit(habit_id)
        event = HabitEvent.create(
            habit_id=habit_id,
            count=count,
            note=note,
            logged_at=logged_at,
        )
        created = self._storage.create_event(event)
        logger.info(
            "Checked off habit id=%s (count=%s) for user %s",
            habit_id,
            count,
            self._user_id,
        )
        return created

    def get_events(self, habit_id: int) -> List[HabitEvent]:
        """Return all events for a habit owned by the current user.

        Args:
            habit_id: The habit's primary key.

        Returns:
            List of HabitEvent instances.

        Raises:
            HabitNotFoundError: If the habit does not exist or belongs to
                another user.
        """
        self.get_habit(habit_id)
        return self._storage.get_events_by_habit(habit_id)

    # --- analytics helpers ------------------------------------------------

    def _build_events_by_habit(self) -> Dict[int, List[HabitEvent]]:
        """Build a mapping of habit_id → events for all user habits.

        Returns:
            Dict mapping habit_id to a list of HabitEvent instances.
        """
        all_events = self._storage.get_events_by_user(self._user_id)
        mapping: Dict[int, List[HabitEvent]] = {}
        for event in all_events:
            mapping.setdefault(event.habit_id, []).append(event)
        return mapping

    def get_streak(self, habit_id: int) -> int:
        """Return the current streak for a habit.

        Args:
            habit_id: The habit's primary key.

        Returns:
            Current streak length (number of consecutive periods).
        """
        habit = self.get_habit(habit_id)
        events = self._storage.get_events_by_habit(habit_id)
        return calculate_streak(events, habit.periodicity)

    def get_longest_streak(self, habit_id: int) -> int:
        """Return the all-time longest streak for a habit.

        Args:
            habit_id: The habit's primary key.

        Returns:
            All-time longest streak length.
        """
        habit = self.get_habit(habit_id)
        events = self._storage.get_events_by_habit(habit_id)
        return calculate_longest_streak(events, habit.periodicity)

    def get_global_longest_streak(self) -> Tuple[str, int]:
        """Return the habit name and streak count with the longest all-time streak.

        Returns:
            Tuple of (habit_name, streak_length).
        """
        habits = self.get_habits()
        events_by_habit = self._build_events_by_habit()
        return get_longest_streak_all(habits, events_by_habit)

    def get_monthly_counts_for(self, habit_id: int) -> Dict[str, int]:
        """Return monthly event-count totals for a habit.

        Args:
            habit_id: The habit's primary key.

        Returns:
            Dict mapping "YYYY-MM" strings to total counts.
        """
        habit = self.get_habit(habit_id)
        events = self._storage.get_events_by_habit(habit_id)
        return get_monthly_counts(habit, events)

    def get_good_vs_bad_summary(self) -> Dict[str, int]:
        """Return total completions split by good vs bad habits.

        Returns:
            Dict with "good_completions" and "bad_occurrences" keys.
        """
        habits = self.get_habits()
        events_by_habit = self._build_events_by_habit()
        return summarise_good_vs_bad(habits, events_by_habit)

    def get_completion_rate(self, habit_id: int) -> float:
        """Return the completion rate for a habit over the last 28 days.

        Args:
            habit_id: The habit's primary key.

        Returns:
            Completion rate in [0.0, 1.0].
        """
        from datetime import date, timedelta

        habit = self.get_habit(habit_id)
        events = self._storage.get_events_by_habit(habit_id)
        today = date.today()
        since = today - timedelta(days=27)
        return calculate_completion_rate(habit, events, since, today)

    def get_struggling_habits(self) -> List[Tuple[Habit, float]]:
        """Return habits with low completion rates over the last 28 days.

        Returns:
            List of (Habit, rate) tuples for habits below 50 % completion.
        """
        from datetime import date, timedelta

        habits = self.get_habits()
        events_by_habit = self._build_events_by_habit()
        today = date.today()
        since = today - timedelta(days=27)
        return get_struggling_habits(habits, events_by_habit, since, today)
