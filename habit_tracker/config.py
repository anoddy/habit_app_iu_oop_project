"""Application configuration loaded from config.ini with environment variable overrides."""

import configparser
import logging
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    """Immutable application configuration.

    Attributes:
        log_level: Python logging level string (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Path to the log file.
        log_format: Log message format string.
        db_path: Path to the SQLite database file.
        app_name: Human-readable application name.
        app_version: Application version string.
    """

    log_level: str
    log_file: str
    log_format: str
    db_path: str
    app_name: str
    app_version: str


def load_config(config_path: str = "config.ini") -> Config:
    """Load configuration from an INI file, with environment variable overrides.

    Args:
        config_path: Path to the INI configuration file.

    Returns:
        A populated Config instance.
    """
    parser = configparser.ConfigParser()
    parser.read(config_path)

    log_level = os.environ.get(
        "HABIT_LOG_LEVEL",
        parser.get("logging", "level", fallback="INFO"),
    )
    log_file = os.environ.get(
        "HABIT_LOG_FILE",
        parser.get("logging", "file", fallback="logs/habit_tracker.log"),
    )
    log_format = parser.get(
        "logging",
        "format",
        fallback="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    db_path = os.environ.get(
        "HABIT_DB_PATH",
        parser.get("database", "path", fallback="habit_tracker.db"),
    )
    app_name = parser.get("app", "name", fallback="Habit Tracker")
    app_version = parser.get("app", "version", fallback="1.0.0")

    return Config(
        log_level=log_level,
        log_file=log_file,
        log_format=log_format,
        db_path=db_path,
        app_name=app_name,
        app_version=app_version,
    )


def setup_logging(config: Config) -> None:
    """Configure application-wide logging from a Config instance.

    Creates the log directory if it does not exist.

    Args:
        config: Populated Config instance.
    """
    log_dir = Path(config.log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    numeric_level = getattr(logging, config.log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format=config.log_format,
        handlers=[
            logging.FileHandler(config.log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logging.getLogger("habit_tracker").setLevel(numeric_level)
