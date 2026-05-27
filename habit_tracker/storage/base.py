"""Abstract storage interface (repository protocol)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from habit_tracker.models.habit import Habit
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.models.user import User


class AbstractStorage(ABC):
    """Contract that all concrete storage backends must fulfil.

    Every method either returns a domain object / list of domain objects
    or raises a subclass of HabitTrackerError on failure.
    """

    # --- users ------------------------------------------------------------

    @abstractmethod
    def create_user(self, user: User) -> User:
        """Persist a new user and return it with its assigned user_id.

        Args:
            user: Unpersisted User instance.

        Returns:
            The same User with user_id populated.
        """

    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Retrieve a user by their unique username.

        Args:
            username: The username to search for.

        Returns:
            The matching User, or None if not found.
        """

    @abstractmethod
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Retrieve a user by their primary key.

        Args:
            user_id: The user's primary key.

        Returns:
            The matching User, or None if not found.
        """

    # --- habits -----------------------------------------------------------

    @abstractmethod
    def create_habit(self, habit: Habit) -> Habit:
        """Persist a new habit and return it with its assigned habit_id.

        Args:
            habit: Unpersisted Habit instance.

        Returns:
            The same Habit with habit_id populated.
        """

    @abstractmethod
    def get_habit_by_id(self, habit_id: int, user_id: int) -> Optional[Habit]:
        """Retrieve an active habit owned by *user_id*.

        Args:
            habit_id: The habit's primary key.
            user_id: The requesting user's ID (access control).

        Returns:
            The matching Habit, or None if not found / not owned by user.
        """

    @abstractmethod
    def get_habits_by_user(self, user_id: int) -> List[Habit]:
        """Return all active habits belonging to *user_id*.

        Args:
            user_id: The requesting user's ID.

        Returns:
            List of active Habit instances.
        """

    @abstractmethod
    def update_habit(self, habit: Habit) -> Habit:
        """Persist changes to an existing habit.

        Args:
            habit: Habit instance with updated fields.

        Returns:
            The updated Habit.
        """

    @abstractmethod
    def delete_habit(self, habit_id: int, user_id: int) -> None:
        """Soft-delete a habit (set is_active = False).

        Args:
            habit_id: The habit's primary key.
            user_id: The requesting user's ID (access control).
        """

    # --- habit events -----------------------------------------------------

    @abstractmethod
    def create_event(self, event: HabitEvent) -> HabitEvent:
        """Persist a new habit event and return it with its assigned event_id.

        Args:
            event: Unpersisted HabitEvent instance.

        Returns:
            The same HabitEvent with event_id populated.
        """

    @abstractmethod
    def get_events_by_habit(self, habit_id: int) -> List[HabitEvent]:
        """Return all events for a given habit, oldest first.

        Args:
            habit_id: The habit's primary key.

        Returns:
            List of HabitEvent instances ordered by logged_at ascending.
        """

    @abstractmethod
    def get_events_by_user(self, user_id: int) -> List[HabitEvent]:
        """Return all events for all habits owned by *user_id*.

        Args:
            user_id: The requesting user's ID.

        Returns:
            List of HabitEvent instances ordered by logged_at ascending.
        """
