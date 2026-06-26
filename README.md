# Habit Tracker

A Python 3.14 CLI habit-tracking application built with OOP, functional analytics, SQLite persistence, and Rich terminal output.

---

## Features

- **Multi-user** — each account sees only its own habits
- **Daily & weekly habits** — correct streak logic for each periodicity
- **Good / bad habit classification** with per-category organisation
- **Functional analytics** — pure functions: streaks, completion rates, monthly counts, good-vs-bad summaries, and filtering habits by periodicity
- **Rich CLI** — coloured tables, progress bars, panels
- **Reminders** — daily nudges, missed-habit alerts, streak celebrations
- **Persistent SQLite storage** — data survives restarts
- **5 predefined habits** seeded with 4 weeks of sample data (demo user)
- **Pytest test suite** (≥80 % coverage threshold)
- **Docker** support
- **Type-checked** with mypy (strict mode)

---

## Project Structure

```
habit_app/
├── config.ini                  # Log level, DB path
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt        # Includes pytest, mypy
├── pyproject.toml              # mypy + pytest config
├── class_diagram.md
├── habit_tracker/
│   ├── config.py               # Config dataclass + logging setup
│   ├── exceptions.py           # Custom exception hierarchy
│   ├── main.py                 # Entry point
│   ├── models/
│   │   ├── user.py             # User (auth, password hashing)
│   │   ├── habit.py            # Habit + HabitType + Periodicity enums
│   │   └── habit_event.py      # HabitEvent
│   ├── storage/
│   │   ├── base.py             # AbstractStorage (ABC)
│   │   └── sqlite_storage.py   # SQLite implementation
│   ├── services/
│   │   ├── user_service.py     # Registration + login
│   │   ├── habit_manager.py    # CRUD + analytics delegation
│   │   └── reminder_service.py # Reminders + celebrations
│   ├── analytics/
│   │   └── analytics.py        # Pure functional analytics
│   ├── ui/
│   │   ├── app.py              # HabitAppUI (Rich CLI)
│   │   └── dashboard.py        # AnalyticsDashboard
│   └── seed/
│       └── seed_data.py        # Demo user + 4-week sample data
└── tests/
    ├── conftest.py
    ├── test_models.py
    ├── test_storage.py
    ├── test_user_service.py
    ├── test_habit_manager.py
    ├── test_analytics.py
    ├── test_dashboard.py
    ├── test_reminder_service.py
    └── test_seed.py
```

---

## Quick Start (local)

### 1 — Clone & enter the directory

```bash
git clone <repo-url>
cd habit_app
```

### 2 — Create and activate a virtual environment

```bash
python -m venv venv
venv\Scripts\Activate.ps1        # Windows (PowerShell)
# source venv/bin/activate       # Linux / macOS
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Run the application

```bash
python -m habit_tracker.main
```

The first run seeds a **demo user** (`demo` / `demo1234`) with 5 predefined habits and 4 weeks of sample data.

### 5 — Adjust logging level (optional)

Edit `config.ini`:

```ini
[logging]
level = DEBUG      # DEBUG | INFO | WARNING | ERROR | CRITICAL
```

Or set the environment variable:

```bash
HABIT_LOG_LEVEL=DEBUG python -m habit_tracker.main
```

---

## Running Tests

### Install dev dependencies

```bash
pip install -r requirements-dev.txt
```

### Run the test suite

```bash
pytest
```

Coverage is enforced at **80 %** (configured in `pyproject.toml`).
To view a full HTML report:

```bash
pytest --cov-report=html
```

### Type checking

```bash
mypy habit_tracker/
```

---

## Docker

### Build

```bash
docker build -t habit-tracker .
```

### Run (interactive — required for the CLI)

```bash
docker run -it --rm \
  -v "$(pwd)/data:/app/data" \
  -e HABIT_DB_PATH=/app/data/habit_tracker.db \
  habit-tracker
```

The `-v` flag persists the database between container runs.

---

## Demo User

| Username | Password   |
|----------|------------|
| `demo`   | `demo1234` |

Predefined habits seeded for the demo user:

| Name               | Type | Periodicity | Category    |
|--------------------|------|-------------|-------------|
| Morning Meditation | good | daily       | Good Habits |
| Morning Stretches  | good | daily       | Good Habits |
| Sauna              | good | weekly      | Good Habits |
| Alcohol            | bad  | daily       | Bad Habits  |
| Kebab Teller       | bad  | weekly      | Bad Habits  |

---

## Architecture

See [`class_diagram.md`](class_diagram.md) for a full class and workflow diagram.

### Key design decisions

| Concern | Approach |
|---------|----------|
| OOP | Habit, HabitEvent, User are rich domain objects with factory class methods |
| Dependency Injection | All services receive `AbstractStorage` (and `user_id`) via constructor injection |
| Analytics | Pure functions in `analytics.py`; no state, no I/O, composable via `pipe()` |
| SOLID | SRP: one class per concern; OCP: new storage via new subclass; DIP: depend on `AbstractStorage` |
| Multi-user isolation | All queries are scoped to `user_id`; storage enforces ownership |
| All dates UTC | `datetime.now(timezone.utc)` everywhere; ISO-8601 in SQLite |
| Logging | `logging` module; level configurable via `config.ini` or env var |

---

## Configuration Reference

`config.ini` (all values overridable via environment variables):

| Section    | Key      | Env var            | Default                     |
|------------|----------|--------------------|-----------------------------|
| `logging`  | `level`  | `HABIT_LOG_LEVEL`  | `INFO`                      |
| `logging`  | `file`   | `HABIT_LOG_FILE`   | `logs/habit_tracker.log`    |
| `database` | `path`   | `HABIT_DB_PATH`    | `habit_tracker.db`          |