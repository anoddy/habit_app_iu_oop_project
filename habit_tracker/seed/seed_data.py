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

# All default habits seeded for every new user.
# (name, habit_type, periodicity, category, target_count)
DEFAULT_HABITS: List[Tuple[str, HabitType, Periodicity, str, int]] = [
    # Morning Routine -------------------------------------------------------
    ("Cold Shower",                    HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Morning Sunlight",               HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Lemon & Honey Tea",              HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Salt/Creatine/Glutamine Water",  HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Morning Meditation",             HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Morning Stretches",              HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Gratitude Journal",              HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Vitamin D Supplement",           HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("L-Theanine Supplement",          HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Omega 3 Supplement",             HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("Intermittent Fast",              HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("4 Eggs",                         HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    ("5 Fruits",                       HabitType.GOOD, Periodicity.DAILY,  "Morning Routine", 1),
    # Good Habits -----------------------------------------------------------
    ("Gym",                            HabitType.GOOD, Periodicity.WEEKLY, "Good Habits",     1),
    ("Sauna",                          HabitType.GOOD, Periodicity.WEEKLY, "Good Habits",     1),
    ("Study Sessions",                 HabitType.GOOD, Periodicity.DAILY,  "Good Habits",     1),
    ("Digital Detox",                  HabitType.GOOD, Periodicity.DAILY,  "Good Habits",     1),
    ("Learn Instrument",               HabitType.GOOD, Periodicity.DAILY,  "Good Habits",     1),
    # Bad Habits ------------------------------------------------------------
    ("Alcohol",                        HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("Weed",                           HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("Smoking Cigarettes",             HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("High Calorie Foods",             HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("Kebab Teller",                   HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("Chips",                          HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    ("Social Media > 30 min",          HabitType.BAD,  Periodicity.DAILY,  "Bad Habits",      1),
    # Night Routine ---------------------------------------------------------
    ("Brush Teeth & Moisturise",       HabitType.GOOD, Periodicity.DAILY,  "Night Routine",   1),
    ("Journal Thoughts",               HabitType.GOOD, Periodicity.DAILY,  "Night Routine",   1),
    ("Bed Time Stretches",             HabitType.GOOD, Periodicity.DAILY,  "Night Routine",   1),
    ("Prepare Morning Water",          HabitType.GOOD, Periodicity.DAILY,  "Night Routine",   1),
    ("Red Light",                      HabitType.GOOD, Periodicity.DAILY,  "Night Routine",   1),
]


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def seed_user_habits(storage: AbstractStorage, user_id: int) -> None:
    """Create the full set of default habits for a newly registered user.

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

    Args:
        storage: Concrete storage backend.
        user_id: The ID of the demo user.
    """
    manager = HabitManager(storage, user_id)
    habits = manager.get_habits()
    by_name: Dict[str, Habit] = {h.name: h for h in habits}

    now = datetime.now(timezone.utc)
    base_day = now - timedelta(days=27)  # 28 days inclusive

    # Days to skip for each group (simulate realistic gaps)
    morning_skip = {2, 9, 17, 24}
    good_daily_skip = {4, 11, 15, 20, 25}
    night_skip = {5, 12, 18, 22, 26}

    morning_habits = [
        "Cold Shower", "Morning Sunlight", "Lemon & Honey Tea",
        "Salt/Creatine/Glutamine Water", "Morning Meditation", "Morning Stretches",
        "Gratitude Journal", "Vitamin D Supplement", "L-Theanine Supplement",
        "Omega 3 Supplement", "Intermittent Fast", "4 Eggs", "5 Fruits",
    ]
    good_daily_habits = ["Study Sessions", "Digital Detox", "Learn Instrument"]
    night_habits = [
        "Brush Teeth & Moisturise", "Journal Thoughts",
        "Bed Time Stretches", "Prepare Morning Water", "Red Light",
    ]
    # Bad habits logged on specific days
    bad_habit_schedule: Dict[str, List[int]] = {
        "Chips":                 [1, 6, 10, 13, 20],
        "Social Media > 30 min": [0, 3, 7, 12, 16, 19, 23, 27],
        "High Calorie Foods":    [5, 14, 21],
    }
    # Weekly habits: completed once per week for 4 weeks
    weekly_habits = ["Gym", "Sauna"]
    weekly_offsets = [2, 9, 16, 23]  # day-of-28-day window to log each week

    for day_offset in range(28):
        logged_at = _utc(base_day + timedelta(days=day_offset))

        for name in morning_habits:
            if day_offset not in morning_skip and name in by_name:
                manager.check_off(by_name[name].habit_id or 0, logged_at=logged_at)

        for name in good_daily_habits:
            if day_offset not in good_daily_skip and name in by_name:
                manager.check_off(by_name[name].habit_id or 0, logged_at=logged_at)

        for name in night_habits:
            if day_offset not in night_skip and name in by_name:
                manager.check_off(by_name[name].habit_id or 0, logged_at=logged_at)

        for name, offsets in bad_habit_schedule.items():
            if day_offset in offsets and name in by_name:
                manager.check_off(by_name[name].habit_id or 0, count=1, logged_at=logged_at)

    for name in weekly_habits:
        if name not in by_name:
            continue
        for offset in weekly_offsets:
            logged_at = _utc(base_day + timedelta(days=offset))
            manager.check_off(by_name[name].habit_id or 0, logged_at=logged_at)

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
