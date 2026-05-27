"""Custom exceptions for the Habit Tracker application."""


class HabitTrackerError(Exception):
    """Base exception for all habit tracker errors."""


class HabitNotFoundError(HabitTrackerError):
    """Raised when a habit cannot be found."""


class HabitAlreadyExistsError(HabitTrackerError):
    """Raised when a habit with the same name already exists for the user."""


class UserNotFoundError(HabitTrackerError):
    """Raised when a user cannot be found."""


class UserAlreadyExistsError(HabitTrackerError):
    """Raised when a user with the same username already exists."""


class AuthenticationError(HabitTrackerError):
    """Raised when user authentication fails."""


class StorageError(HabitTrackerError):
    """Raised when a storage operation fails."""


class ValidationError(HabitTrackerError):
    """Raised when input validation fails."""
