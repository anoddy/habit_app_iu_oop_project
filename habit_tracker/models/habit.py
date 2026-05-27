"""Habit domain model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class HabitType(str, Enum):
    """Whether the habit is a behaviour to cultivate or to reduce.

    Attributes:
        GOOD: A positive habit the user wants to maintain.
        BAD: A negative habit the user wants to eliminate.
    """

    GOOD = "good"
    BAD = "bad"


class Periodicity(str, Enum):
    """How frequently a habit is expected to be completed.

    Attributes:
        DAILY: The habit should be completed every day.
        WEEKLY: The habit should be completed once per week.
    """

    DAILY = "daily"
    WEEKLY = "weekly"


@dataclass
class Habit:
    """Represents a single tracked habit belonging to a user.

    Attributes:
        name: Human-readable name of the habit.
        habit_type: Whether this is a good or bad habit.
        periodicity: Daily or weekly frequency.
        category: Organisational category (e.g. "Morning Routine").
        user_id: Foreign key referencing the owning User.
        target_count: Expected number of completions per period.
        created_at: UTC timestamp when the habit was created.
        is_active: False when the habit has been soft-deleted.
        habit_id: Auto-assigned integer primary key (None before persistence).
    """

    name: str
    habit_type: HabitType
    periodicity: Periodicity
    category: str
    user_id: int
    target_count: int = 1
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    habit_id: Optional[int] = None

    # --- factory ----------------------------------------------------------

    @classmethod
    def create(
        cls,
        name: str,
        habit_type: HabitType,
        periodicity: Periodicity,
        category: str,
        user_id: int,
        target_count: int = 1,
    ) -> "Habit":
        """Construct a new Habit with UTC creation timestamp.

        Args:
            name: Habit name.
            habit_type: GOOD or BAD.
            periodicity: DAILY or WEEKLY.
            category: Organisational category.
            user_id: ID of the owning user.
            target_count: Desired completions per period.

        Returns:
            A new, unpersisted Habit instance.
        """
        return cls(
            name=name.strip(),
            habit_type=habit_type,
            periodicity=periodicity,
            category=category.strip(),
            user_id=user_id,
            target_count=max(1, target_count),
        )

    def deactivate(self) -> None:
        """Soft-delete this habit by setting is_active to False."""
        self.is_active = False

    def __repr__(self) -> str:
        return (
            f"Habit(habit_id={self.habit_id!r}, name={self.name!r}, "
            f"periodicity={self.periodicity.value!r})"
        )
