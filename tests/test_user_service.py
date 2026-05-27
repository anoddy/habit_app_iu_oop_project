"""Tests for UserService."""

from __future__ import annotations

import pytest

from habit_tracker.exceptions import AuthenticationError, UserAlreadyExistsError
from habit_tracker.services.user_service import UserService
from habit_tracker.storage.sqlite_storage import SQLiteStorage


@pytest.fixture()
def svc() -> UserService:
    return UserService(SQLiteStorage(":memory:"))


class TestRegister:
    def test_register_creates_user(self, svc: UserService) -> None:
        user = svc.register("alice", "pass123")
        assert user.user_id is not None
        assert user.username == "alice"

    def test_duplicate_username_raises(self, svc: UserService) -> None:
        svc.register("alice", "pass")
        with pytest.raises(UserAlreadyExistsError):
            svc.register("alice", "other")

    def test_blank_username_raises(self, svc: UserService) -> None:
        with pytest.raises(ValueError):
            svc.register("  ", "pass")

    def test_blank_password_raises(self, svc: UserService) -> None:
        with pytest.raises(ValueError):
            svc.register("alice", "")

    def test_username_stripped(self, svc: UserService) -> None:
        user = svc.register("  bob  ", "pass")
        assert user.username == "bob"


class TestLogin:
    def test_login_success(self, svc: UserService) -> None:
        svc.register("alice", "secret")
        user = svc.login("alice", "secret")
        assert user.username == "alice"

    def test_login_wrong_password(self, svc: UserService) -> None:
        svc.register("alice", "secret")
        with pytest.raises(AuthenticationError):
            svc.login("alice", "wrong")

    def test_login_unknown_user(self, svc: UserService) -> None:
        with pytest.raises(AuthenticationError):
            svc.login("nobody", "pass")


class TestGetUserById:
    def test_returns_user(self, svc: UserService) -> None:
        user = svc.register("alice", "pass")
        found = svc.get_user_by_id(user.user_id or 0)
        assert found.username == "alice"

    def test_missing_raises(self, svc: UserService) -> None:
        from habit_tracker.exceptions import UserNotFoundError
        with pytest.raises(UserNotFoundError):
            svc.get_user_by_id(9999)
