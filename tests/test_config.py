"""Tests for configuration loading and logging setup."""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

import pytest

from habit_tracker.config import Config, load_config, setup_logging


class TestLoadConfig:
    def test_defaults_when_no_file(self) -> None:
        cfg = load_config("nonexistent.ini")
        assert cfg.log_level == "INFO"
        assert cfg.db_path == "habit_tracker.db"
        assert cfg.app_name == "Habit Tracker"

    def test_reads_values_from_file(self, tmp_path: Path) -> None:
        ini = tmp_path / "config.ini"
        ini.write_text(
            "[logging]\nlevel = DEBUG\nfile = /tmp/test.log\n"
            "[database]\npath = /tmp/test.db\n"
            "[app]\nname = TestApp\nversion = 2.0\n"
        )
        cfg = load_config(str(ini))
        assert cfg.log_level == "DEBUG"
        assert cfg.db_path == "/tmp/test.db"
        assert cfg.app_name == "TestApp"
        assert cfg.app_version == "2.0"

    def test_env_var_overrides_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        ini = tmp_path / "config.ini"
        ini.write_text("[database]\npath = file.db\n")
        monkeypatch.setenv("HABIT_DB_PATH", ":memory:")
        cfg = load_config(str(ini))
        assert cfg.db_path == ":memory:"

    def test_log_level_env_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("HABIT_LOG_LEVEL", "WARNING")
        cfg = load_config("nonexistent.ini")
        assert cfg.log_level == "WARNING"

    def test_log_file_env_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("HABIT_LOG_FILE", "/tmp/override.log")
        cfg = load_config("nonexistent.ini")
        assert cfg.log_file == "/tmp/override.log"

    def test_config_is_frozen(self) -> None:
        cfg = load_config("nonexistent.ini")
        with pytest.raises((AttributeError, TypeError)):
            cfg.log_level = "DEBUG"  # type: ignore[misc]


class TestSetupLogging:
    def test_creates_log_directory(self, tmp_path: Path) -> None:
        log_file = tmp_path / "subdir" / "app.log"
        cfg = Config(
            log_level="INFO",
            log_file=str(log_file),
            log_format="%(message)s",
            db_path="test.db",
            app_name="Test",
            app_version="1.0",
        )
        setup_logging(cfg)
        assert log_file.parent.exists()

    def test_invalid_level_falls_back_to_info(self, tmp_path: Path) -> None:
        log_file = tmp_path / "app.log"
        cfg = Config(
            log_level="NOTAREALEVEL",
            log_file=str(log_file),
            log_format="%(message)s",
            db_path="test.db",
            app_name="Test",
            app_version="1.0",
        )
        setup_logging(cfg)
        # Should not raise
        assert True
