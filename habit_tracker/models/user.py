"""User domain model."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class User:
    """Represents an application user.

    Attributes:
        username: Unique username chosen by the user.
        password_hash: PBKDF2-HMAC-SHA256 hash of the user's password.
        created_at: UTC timestamp of account creation.
        user_id: Auto-assigned integer primary key (None before persistence).
    """

    username: str
    password_hash: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    user_id: Optional[int] = None

    # --- factory ---------------------------------------------------------

    @classmethod
    def create(cls, username: str, password: str) -> "User":
        """Create a new User with a hashed password.

        Args:
            username: The desired username.
            password: The plaintext password to hash.

        Returns:
            A new User instance (not yet persisted).
        """
        return cls(
            username=username.strip(),
            password_hash=cls._hash_password(password),
        )

    # --- auth -------------------------------------------------------------

    def verify_password(self, password: str) -> bool:
        """Check whether *password* matches the stored hash.

        Args:
            password: Plaintext password to verify.

        Returns:
            True if the password is correct, False otherwise.
        """
        salt, _ = self.password_hash.split(":", 1)
        candidate = self._hash_password(password, bytes.fromhex(salt))
        return candidate == self.password_hash

    # --- helpers ----------------------------------------------------------

    @staticmethod
    def _hash_password(password: str, salt: Optional[bytes] = None) -> str:
        """Derive a PBKDF2-HMAC-SHA256 hash from *password*.

        Args:
            password: Plaintext password.
            salt: Optional 16-byte salt; generated randomly when omitted.

        Returns:
            Hex-encoded string in the form ``<salt_hex>:<hash_hex>``.
        """
        if salt is None:
            salt = os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260_000)
        return f"{salt.hex()}:{dk.hex()}"

    def __repr__(self) -> str:
        return f"User(user_id={self.user_id!r}, username={self.username!r})"
