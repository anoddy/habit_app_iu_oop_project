"""Seed module: default habits for new users and demo sample data."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from habit_tracker.exceptions import HabitAlreadyExistsError
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.services.user_service import UserService
from habit_tracker.storage.base import AbstractStorage

logger = logging.getLogger(__name__)

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo1234"

# The 5 predefined habits seeded for every new user.
# (name, habit_type, periodicity, category, target_count)
DEFAULT_HABITS: List[Tuple[str, HabitType, Periodicity, str, int]] = [
    ("Morning Meditation", HabitType.GOOD, Periodicity.DAILY,  "Good Habits", 1),
    ("Morning Stretches",  HabitType.GOOD, Periodicity.DAILY,  "Good Habits", 1),
    ("Sauna",              HabitType.GOOD, Periodicity.WEEKLY, "Good Habits", 1),
    ("Alcohol",            HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",  1),
    ("Kebab Teller",       HabitType.BAD,  Periodicity.WEEKLY, "Bad Habits",  1),
]


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def seed_user_habits(storage: AbstractStorage, user_id: int) -> None:
    """Create the 5 default habits for a newly registered user.

    Safe to call multiple times — silently skips habits that already exist.
    Does NOT add any historical event data (that is done separately for demo).

    Args:
        storage: Concrete storage backend.
        user_id: The ID of the user to seed habits for.
    """
    manager = HabitManager(storage, user_id)
    created = 0
    for name, htype, period, category, target in DEFAULT_HABITS:
        try:
            manager.create_habit(name, htype, period, category, target)
            created += 1
        except HabitAlreadyExistsError:
            pass
    logger.info("Seeded %d default habits for user id=%s", created, user_id)


def _add_demo_events(storage: AbstractStorage, user_id: int) -> None:
    """Add 4 weeks of realistic sample event data for the demo user.

    Covers all 5 predefined habits across both periodicities and both
    habit types, with deliberate gaps so streaks and completion rates
    are meaningful when analysed.

    Args:
        storage: Concrete storage backend.
        user_id: The ID of the demo user.
    """
    manager = HabitManager(storage, user_id)
    habits = manager.get_habits()
    by_name: Dict[str, Habit] = {h.name: h for h in habits}

    now = datetime.now(timezone.utc)
    base_day = now - timedelta(days=27)  # 28 days inclusive

    # Daily good habits: logged most days, with a few realistic misses.
    daily_good_skip = {
        "Morning Meditation": {3, 11, 20},
        "Morning Stretches":  {5, 6, 14, 22, 25},
    }
    # Daily bad habit: occurred on a handful of scattered days.
    alcohol_days = {2, 9, 10, 16, 23, 24}
    # Weekly good habit: completed each of the 4 weeks.
    sauna_offsets = [2, 9, 16, 23]
    # Weekly bad habit: occurred in 2 of the 4 weeks.
    kebab_offsets = [4, 18]

    for day_offset in range(28):
        logged_at = _utc(base_day + timedelta(days=day_offset))

        for name, skip in daily_good_skip.items():
            if day_offset not in skip and name in by_name:
                manager.check_off(by_name[name].habit_id or 0, logged_at=logged_at)

        if day_offset in alcohol_days and "Alcohol" in by_name:
            manager.check_off(by_name["Alcohol"].habit_id or 0, count=1, logged_at=logged_at)

    if "Sauna" in by_name:
        for offset in sauna_offsets:
            logged_at = _utc(base_day + timedelta(days=offset))
            manager.check_off(by_name["Sauna"].habit_id or 0, logged_at=logged_at)

    if "Kebab Teller" in by_name:
        for offset in kebab_offsets:
            logged_at = _utc(base_day + timedelta(days=offset))
            manager.check_off(by_name["Kebab Teller"].habit_id or 0, count=1, logged_at=logged_at)

    logger.info("Added 4-week demo event data for user id=%s", user_id)


def seed_database(storage: AbstractStorage) -> None:
    """Bootstrap the demo user with default habits and 4 weeks of sample data.

    Safe to call on every app start — skips if the demo user already exists.

    Args:
        storage: Concrete storage backend to seed.
    """
    existing = storage.get_user_by_username(DEMO_USERNAME)
    if existing is not None:
        logger.debug("Demo user already exists — skipping database seed.")
        return

    user_service = UserService(storage)
    user = user_service.register(DEMO_USERNAME, DEMO_PASSWORD)
    seed_user_habits(storage, user.user_id or 0)
    _add_demo_events(storage, user.user_id or 0)
    logger.info("Demo database seeded (user='%s').", DEMO_USERNAME)