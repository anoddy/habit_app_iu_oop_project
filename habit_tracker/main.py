"""Application entry point."""

from __future__ import annotations

import sys

from habit_tracker.config import load_config, setup_logging
from habit_tracker.seed.seed_data import seed_database
from habit_tracker.storage.sqlite_storage import SQLiteStorage
from habit_tracker.ui.app import HabitAppUI


def main() -> None:
    """Bootstrap and run the Habit Tracker CLI."""
    config = load_config()
    setup_logging(config)

    storage = SQLiteStorage(config.db_path)
    seed_database(storage)

    app = HabitAppUI(config=config, storage=storage)
    app.run()


if __name__ == "__main__":
    main()
