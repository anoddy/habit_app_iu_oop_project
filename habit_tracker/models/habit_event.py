"""HabitEvent domain model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class HabitEvent:
    """Records a single completion or occurrence of a habit.

    Each time the user checks off a habit (or logs a count for a bad habit),
    a HabitEvent is created and persisted.

    Attributes:
        habit_id: Foreign key referencing the parent Habit.
        logged_at: UTC timestamp when the event was recorded.
        count: Number of occurrences (useful for counting bad habits).
        note: Optional free-text annotation from the user.
        event_id: Auto-assigned integer primary key (None before persistence).
    """

    habit_id: int
    logged_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    count: int = 1
    note: str = ""
    event_id: Optional[int] = None

    # --- factory ----------------------------------------------------------

    @classmethod
    def create(
        cls,
        habit_id: int,
        count: int = 1,
        note: str = "",
        logged_at: Optional[datetime] = None,
    ) -> "HabitEvent":
        """Construct a new HabitEvent.

        Args:
            habit_id: ID of the habit being logged.
            count: How many times the habit occurred.
            note: Optional textual note.
            logged_at: UTC timestamp; defaults to now.

        Returns:
            A new, unpersisted HabitEvent.
        """
        return cls(
            habit_id=habit_id,
            logged_at=logged_at or datetime.now(timezone.utc),
            count=max(1, count),
            note=note,
        )

    def __repr__(self) -> str:
        return (
            f"HabitEvent(event_id={self.event_id!r}, habit_id={self.habit_id!r}, "
            f"logged_at={self.logged_at.isoformat()!r}, count={self.count!r})"
        )
