"""Main CLI application built with Rich."""

from __future__ import annotations

import logging
import sys
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.table import Table
from rich.text import Text

from habit_tracker.config import Config
from habit_tracker.exceptions import (
    AuthenticationError,
    HabitAlreadyExistsError,
    HabitNotFoundError,
    UserAlreadyExistsError,
)
from habit_tracker.models.habit import HabitType, Periodicity
from habit_tracker.models.user import User
from habit_tracker.seed.seed_data import seed_user_habits
from habit_tracker.services.habit_manager import HabitManager
from habit_tracker.services.reminder_service import ReminderService
from habit_tracker.services.user_service import UserService
from habit_tracker.storage.base import AbstractStorage
from habit_tracker.storage.sqlite_storage import SQLiteStorage
from habit_tracker.ui.dashboard import AnalyticsDashboard

logger = logging.getLogger(__name__)


class HabitAppUI:
    """Rich-powered command-line interface for the Habit Tracker.

    Orchestrates authentication and delegates all habit operations to the
    service layer via constructor-injected dependencies.

    Args:
        config: Loaded application configuration.
        storage: Storage backend (injected; defaults to SQLiteStorage).
        console: Rich Console instance (injected for testability).
    """

    def __init__(
        self,
        config: Config,
        storage: Optional[AbstractStorage] = None,
        console: Optional[Console] = None,
    ) -> None:
        self._config = config
        self._storage: AbstractStorage = storage or SQLiteStorage(config.db_path)
        self._console = console or Console()
        self._current_user: Optional[User] = None
        self._manager: Optional[HabitManager] = None
        self._reminder: Optional[ReminderService] = None
        self._dashboard: Optional[AnalyticsDashboard] = None
        self._user_service = UserService(self._storage)

    # --- session -----------------------------------------------------------

    def _init_session(self, user: User) -> None:
        """Initialise per-user services after login.

        Args:
            user: The authenticated user.
        """
        self._current_user = user
        self._manager = HabitManager(self._storage, user.user_id or 0)
        self._reminder = ReminderService(self._storage, user.user_id or 0)
        self._dashboard = AnalyticsDashboard(self._manager, self._console)

    def _require_session(self) -> HabitManager:
        """Assert a user is logged in and return the HabitManager.

        Returns:
            The active HabitManager.

        Raises:
            RuntimeError: If called without an active session.
        """
        if self._manager is None:
            raise RuntimeError("No active session — please log in first.")
        return self._manager

    # --- auth screens -----------------------------------------------------

    def _screen_auth(self) -> bool:
        """Show login/register menu.

        Returns:
            True if a session was successfully established.
        """
        self._console.print(
            Panel(
                "[bold cyan]Welcome to Habit Tracker[/bold cyan]\n"
                "Track your daily and weekly habits with ease.",
                title=self._config.app_name,
            )
        )
        while True:
            self._console.print("\n[1] Login  [2] Register  [0] Quit")
            choice = Prompt.ask("Select", choices=["0", "1", "2"], default="1")
            if choice == "0":
                return False
            if choice == "1":
                return self._do_login()
            if choice == "2":
                return self._do_register()
        return False  # unreachable

    def _do_login(self) -> bool:
        username = Prompt.ask("Username")
        password = Prompt.ask("Password", password=True)
        try:
            user = self._user_service.login(username, password)
            self._init_session(user)
            self._console.print(f"[green]Welcome back, {user.username}![/green]")
            return True
        except AuthenticationError as exc:
            self._console.print(f"[red]Login failed: {exc}[/red]")
            return False

    def _do_register(self) -> bool:
        username = Prompt.ask("Choose a username")
        password = Prompt.ask("Choose a password", password=True)
        confirm = Prompt.ask("Confirm password", password=True)
        if password != confirm:
            self._console.print("[red]Passwords do not match.[/red]")
            return False
        try:
            user = self._user_service.register(username, password)
            self._console.print("[dim]Setting up your default habits…[/dim]")
            seed_user_habits(self._storage, user.user_id or 0)
            self._init_session(user)
            self._console.print(
                f"[green]Account created! Welcome, {user.username}![/green]\n"
                f"[dim]5 default habits have been added to your account.[/dim]"
            )
            return True
        except (UserAlreadyExistsError, ValueError) as exc:
            self._console.print(f"[red]Registration failed: {exc}[/red]")
            return False

    # --- main menu --------------------------------------------------------

    def _show_reminders(self) -> None:
        if self._reminder is None:
            return
        daily = self._reminder.get_daily_reminders()
        missed = self._reminder.get_missed_habits()
        celebrations = self._reminder.get_streak_celebrations()
        for msg in daily:
            self._console.print(f"[yellow]⏰ {msg}[/yellow]")
        for msg in missed:
            self._console.print(f"[red]⚠ {msg}[/red]")
        for msg in celebrations:
            self._console.print(f"[magenta]🎉 {msg}[/magenta]")

    def _main_menu(self) -> None:
        """Run the main menu loop until the user exits."""
        assert self._current_user is not None
        self._show_reminders()

        options = {
            "1": ("View habits", self._screen_view_habits),
            "2": ("Check off habit", self._screen_check_off),
            "3": ("Add habit", self._screen_add_habit),
            "4": ("Edit habit", self._screen_edit_habit),
            "5": ("Delete habit", self._screen_delete_habit),
            "6": ("Analytics dashboard", self._screen_analytics),
            "0": ("Logout", None),
        }

        while True:
            self._console.print(
                Panel(
                    f"Logged in as [bold]{self._current_user.username}[/bold]",
                    title="Main Menu",
                )
            )
            for key, (label, _) in options.items():
                self._console.print(f"  [{key}] {label}")

            choice = Prompt.ask("Select", choices=list(options.keys()), default="1")
            if choice == "0":
                self._console.print("[dim]Logged out.[/dim]")
                break
            _, action = options[choice]
            if action:
                try:
                    action()
                except (HabitNotFoundError, HabitAlreadyExistsError, ValueError) as exc:
                    self._console.print(f"[red]Error: {exc}[/red]")
                except Exception as exc:
                    logger.exception("Unexpected error in menu action")
                    self._console.print(f"[red]Unexpected error: {exc}[/red]")

    # --- sub-screens ------------------------------------------------------

    def _screen_view_habits(self) -> None:
        assert self._dashboard is not None
        self._dashboard.show_habits()

    def _screen_check_off(self) -> None:
        manager = self._require_session()
        assert self._dashboard is not None
        self._dashboard.show_habits()
        habit_id = IntPrompt.ask("Enter Habit ID to check off")
        note = Prompt.ask("Note (optional)", default="")
        manager.check_off(habit_id, note=note)
        self._console.print("[green]Habit logged![/green]")

    def _screen_add_habit(self) -> None:
        manager = self._require_session()
        name = Prompt.ask("Habit name")

        self._console.print("[1] good  [2] bad")
        type_choice = Prompt.ask("Type", choices=["1", "2"], default="1")
        habit_type = HabitType.GOOD if type_choice == "1" else HabitType.BAD

        self._console.print("[1] daily  [2] weekly")
        period_choice = Prompt.ask("Periodicity", choices=["1", "2"], default="1")
        periodicity = Periodicity.DAILY if period_choice == "1" else Periodicity.WEEKLY

        category = Prompt.ask("Category", default="General")
        target = IntPrompt.ask("Target count per period", default=1)

        habit = manager.create_habit(name, habit_type, periodicity, category, target)
        self._console.print(
            f"[green]Created habit '{habit.name}' (id={habit.habit_id}).[/green]"
        )

    def _screen_edit_habit(self) -> None:
        manager = self._require_session()
        assert self._dashboard is not None
        self._dashboard.show_habits()
        habit_id = IntPrompt.ask("Enter Habit ID to edit")
        habit = manager.get_habit(habit_id)

        self._console.print(
            f"\nEditing [bold]{habit.name}[/bold] "
            f"(press Enter to keep current value)"
        )

        new_name = Prompt.ask("Name", default=habit.name)

        self._console.print(f"[1] good  [2] bad  (current: {habit.habit_type.value})")
        type_choice = Prompt.ask("Type", choices=["1", "2", ""], default="")
        new_type = (
            HabitType.GOOD if type_choice == "1"
            else HabitType.BAD if type_choice == "2"
            else None
        )

        self._console.print(f"[1] daily  [2] weekly  (current: {habit.periodicity.value})")
        period_choice = Prompt.ask("Periodicity", choices=["1", "2", ""], default="")
        new_period = (
            Periodicity.DAILY if period_choice == "1"
            else Periodicity.WEEKLY if period_choice == "2"
            else None
        )

        new_category = Prompt.ask("Category", default=habit.category)
        new_target = IntPrompt.ask("Target count per period", default=habit.target_count)

        updated = manager.edit_habit(
            habit_id,
            name=new_name if new_name != habit.name else None,
            habit_type=new_type,
            periodicity=new_period,
            category=new_category if new_category != habit.category else None,
            target_count=new_target if new_target != habit.target_count else None,
        )
        self._console.print(f"[green]Habit '{updated.name}' updated.[/green]")

    def _screen_delete_habit(self) -> None:
        manager = self._require_session()
        assert self._dashboard is not None
        self._dashboard.show_habits()
        habit_id = IntPrompt.ask("Enter Habit ID to delete")
        habit = manager.get_habit(habit_id)
        confirmed = Confirm.ask(f"Delete '{habit.name}'?", default=False)
        if confirmed:
            manager.delete_habit(habit_id)
            self._console.print("[green]Habit deleted.[/green]")
        else:
            self._console.print("[dim]Cancelled.[/dim]")

    def _screen_analytics(self) -> None:
        assert self._dashboard is not None
        options = {
            "1": ("Streaks", self._dashboard.show_streaks),
            "2": ("Completion rates", self._dashboard.show_completion_rates),
            "3": ("Good vs bad summary", self._dashboard.show_good_vs_bad_summary),
            "4": ("Struggling habits", self._dashboard.show_struggling_habits),
            "5": ("Monthly summary for a habit", self._screen_monthly),
            "6": ("Habits by periodicity", self._screen_habits_by_periodicity),
            "0": ("Back", None),
        }
        while True:
            self._console.print("\n[bold]Analytics[/bold]")
            for key, (label, _) in options.items():
                self._console.print(f"  [{key}] {label}")

            choice = Prompt.ask("Select", choices=list(options.keys()), default="1")
            if choice == "0":
                break
            _, action = options[choice]
            if action:
                action()

    def _screen_monthly(self) -> None:
        assert self._dashboard is not None
        self._dashboard.show_habits()
        habit_id = IntPrompt.ask("Enter Habit ID")
        self._dashboard.show_monthly_summary(habit_id)

    def _screen_habits_by_periodicity(self) -> None:
        assert self._dashboard is not None
        self._console.print("[1] daily  [2] weekly")
        choice = Prompt.ask("Periodicity", choices=["1", "2"], default="1")
        periodicity = Periodicity.DAILY if choice == "1" else Periodicity.WEEKLY
        self._dashboard.show_habits_by_periodicity(periodicity)

    # --- entry point ------------------------------------------------------

    def run(self) -> None:
        """Start the application.  Loops until the user exits."""
        try:
            while True:
                logged_in = self._screen_auth()
                if not logged_in:
                    self._console.print("[dim]Goodbye![/dim]")
                    break
                self._main_menu()
                if not Confirm.ask("Log in again?", default=False):
                    self._console.print("[dim]Goodbye![/dim]")
                    break
        except KeyboardInterrupt:
            self._console.print("\n[dim]Interrupted — goodbye![/dim]")
