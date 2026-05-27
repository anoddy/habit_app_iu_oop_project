"""User management service."""

from __future__ import annotations

import logging

from habit_tracker.exceptions import (
    AuthenticationError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from habit_tracker.models.user import User
from habit_tracker.storage.base import AbstractStorage

logger = logging.getLogger(__name__)


class UserService:
    """Handles user registration and authentication.

    Uses constructor injection to receive the storage backend, enabling
    easy substitution during testing.

    Args:
        storage: Concrete storage implementation to use for persistence.
    """

    def __init__(self, storage: AbstractStorage) -> None:
        self._storage = storage

    def register(self, username: str, password: str) -> User:
        """Create a new user account.

        Args:
            username: Desired username (must be unique).
            password: Plaintext password (will be hashed before storage).

        Returns:
            The persisted User with a populated user_id.

        Raises:
            UserAlreadyExistsError: If the username is already taken.
            ValidationError: If the username or password is blank.
        """
        username = username.strip()
        if not username:
            raise ValueError("Username cannot be blank.")
        if not password:
            raise ValueError("Password cannot be blank.")

        if self._storage.get_user_by_username(username) is not None:
            raise UserAlreadyExistsError(f"Username '{username}' is already taken.")

        user = User.create(username, password)
        created = self._storage.create_user(user)
        logger.info("Registered new user '%s'", created.username)
        return created

    def login(self, username: str, password: str) -> User:
        """Authenticate a user and return their account.

        Args:
            username: The user's username.
            password: The user's plaintext password.

        Returns:
            The authenticated User.

        Raises:
            AuthenticationError: If the credentials are invalid.
        """
        user = self._storage.get_user_by_username(username.strip())
        if user is None or not user.verify_password(password):
            raise AuthenticationError("Invalid username or password.")

        logger.info("User '%s' logged in.", username)
        return user

    def get_user_by_id(self, user_id: int) -> User:
        """Retrieve a user by their primary key.

        Args:
            user_id: The user's primary key.

        Returns:
            The matching User.

        Raises:
            UserNotFoundError: If no user with that ID exists.
        """
        user = self._storage.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User with id={user_id} not found.")
        return user
