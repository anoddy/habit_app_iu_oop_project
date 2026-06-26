"""Analytics dashboard — Rich-rendered summaries of habit progress."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.text import Text

from habit_tracker.analytics.analytics import (
    calculate_completion_rate,
    calculate_longest_streak,
    calculate_streak,
    filter_by_periodicity,
    filter_by_type,
    get_longest_streak_all,
    get_monthly_counts,
    get_struggling_habits,
    summarise_good_vs_bad,
)
from habit_tracker.models.habit import Habit, HabitType, Periodicity
from habit_tracker.models.habit_event import HabitEvent
from habit_tracker.services.habit_manager import HabitManager

logger = logging.getLogger(__name__)

_TYPE_COLOUR = {HabitType.GOOD: "green", HabitType.BAD: "red"}
_PERIOD_ICON = {Periodicity.DAILY: "☀", Periodicity.WEEKLY: "📅"}


class AnalyticsDashboard:
    """Renders habit analytics to a Rich Console.

    Uses constructor injection to receive the HabitManager and Console,
    making it straightforward to swap implementations in tests.

    Args:
        habit_manager: Service used to query habits and analytics.
        console: Rich Console instance used for output.
    """

    def __init__(self, habit_manager: HabitManager, console: Optional[Console] = None) -> None:
        self._manager = habit_manager
        self._console = console or Console()

    # --- public display methods -------------------------------------------

    def show_habits(self) -> None:
        """Display all active habits in a Rich table."""
        habits = self._manager.get_habits()
        if not habits:
            self._console.print("[yellow]No habits tracked yet.[/yellow]")
            return

        table = Table(title="Your Habits", show_lines=True)
        table.add_column("#", style="dim", width=4)
        table.add_column("Name", style="bold")
        table.add_column("Type")
        table.add_column("Period")
        table.add_column("Category")
        table.add_column("Target")
        table.add_column("Streak")

        events_by_habit = self._manager._build_events_by_habit()

        for habit in habits:
            evs = events_by_habit.get(habit.habit_id or 0, [])
            streak = calculate_streak(evs, habit.periodicity)
            colour = _TYPE_COLOUR[habit.habit_type]
            icon = _PERIOD_ICON[habit.periodicity]
            table.add_row(
                str(habit.habit_id),
                f"[{colour}]{habit.name}[/{colour}]",
                habit.habit_type.value,
                f"{icon} {habit.periodicity.value}",
                habit.category,
                str(habit.target_count),
                str(streak),
            )

        self._console.print(table)

    def show_streaks(self) -> None:
        """Display current and longest streak for every active habit."""
        habits = self._manager.get_habits()
        if not habits:
            self._console.print("[yellow]No habits to show streaks for.[/yellow]")
            return

        events_by_habit = self._manager._build_events_by_habit()

        table = Table(title="Streaks", show_lines=True)
        table.add_column("Name", style="bold")
        table.add_column("Period")
        table.add_column("Current Streak", justify="right")
        table.add_column("Longest Streak", justify="right")

        for habit in habits:
            evs = events_by_habit.get(habit.habit_id or 0, [])
            current = calculate_streak(evs, habit.periodicity)
            longest = calculate_longest_streak(evs, habit.periodicity)
            icon = _PERIOD_ICON[habit.periodicity]
            table.add_row(
                habit.name,
                f"{icon} {habit.periodicity.value}",
                f"[cyan]{current}[/cyan]",
                f"[green]{longest}[/green]",
            )

        best_name, best_streak = get_longest_streak_all(habits, events_by_habit)
        self._console.print(table)
        self._console.print(
            Panel(
                f"[bold green]All-time champion:[/bold green] {best_name} "
                f"([yellow]{best_streak}[/yellow] periods)",
                title="Best Streak",
            )
        )

    def show_monthly_summary(self, habit_id: int) -> None:
        """Display a monthly count table for the specified habit.

        Args:
            habit_id: Primary key of the habit to summarise.
        """
        habit = self._manager.get_habit(habit_id)
        monthly = self._manager.get_monthly_counts_for(habit_id)

        if not monthly:
            self._console.print(f"[yellow]No events logged for '{habit.name}' yet.[/yellow]")
            return

        table = Table(title=f"Monthly Summary — {habit.name}", show_lines=True)
        table.add_column("Month")
        table.add_column("Total Count", justify="right")

        for month, count in monthly.items():
            table.add_row(month, str(count))

        self._console.print(table)

    def show_good_vs_bad_summary(self) -> Dict[str, int]:
        """Display and return good-vs-bad habit completion summary.

        Returns:
            Dict with ``good_completions`` and ``bad_occurrences`` keys.
        """
        summary = self._manager.get_good_vs_bad_summary()
        panel_text = (
            f"[green]Good habit completions:[/green] {summary['good_completions']}\n"
            f"[red]Bad habit occurrences:[/red]   {summary['bad_occurrences']}"
        )
        self._console.print(Panel(panel_text, title="Good vs Bad Summary"))
        return summary

    def show_completion_rates(self) -> None:
        """Display completion-rate progress bars for every active habit."""
        habits = self._manager.get_habits()
        if not habits:
            self._console.print("[yellow]No habits to show rates for.[/yellow]")
            return

        today = date.today()
        since = today - timedelta(days=27)
        events_by_habit = self._manager._build_events_by_habit()

        table = Table(title="Completion Rates (last 28 days)", show_lines=True)
        table.add_column("Name", style="bold")
        table.add_column("Rate", justify="right")
        table.add_column("Bar")

        for habit in habits:
            evs = events_by_habit.get(habit.habit_id or 0, [])
            rate = calculate_completion_rate(habit, evs, since, today)
            pct = int(rate * 100)
            bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
            colour = "green" if pct >= 70 else ("yellow" if pct >= 40 else "red")
            table.add_row(habit.name, f"{pct}%", f"[{colour}]{bar}[/{colour}]")

        self._console.print(table)

    def show_struggling_habits(self) -> None:
        """Display habits that are below the 50 % completion threshold."""
        struggling = self._manager.get_struggling_habits()
        if not struggling:
            self._console.print("[green]All habits are on track![/green]")
            return

        table = Table(title="Struggling Habits (<50% completion in last 28 days)", show_lines=True)
        table.add_column("Name", style="bold")
        table.add_column("Completion Rate", justify="right")

        for habit, rate in struggling:
            pct = int(rate * 100)
            table.add_row(habit.name, f"[red]{pct}%[/red]")

        self._console.print(table)

    def show_habits_by_periodicity(self, periodicity: Periodicity) -> None:
        """Display all habits matching the given periodicity."""
        all_habits = self._manager.get_habits()
        matching = filter_by_periodicity(all_habits, periodicity)
        if not matching:
            self._console.print(
                f"[yellow]No {periodicity.value} habits found.[/yellow]"
            )
            return

        table = Table(title=f"{periodicity.value.capitalize()} Habits", show_lines=True)
        table.add_column("#", style="dim", width=4)
        table.add_column("Name", style="bold")
        table.add_column("Type")
        table.add_column("Category")

        for habit in matching:
            colour = _TYPE_COLOUR[habit.habit_type]
            table.add_row(
                str(habit.habit_id),
                f"[{colour}]{habit.name}[/{colour}]",
                habit.habit_type.value,
                habit.category,
        )
        self._console.print(table)
