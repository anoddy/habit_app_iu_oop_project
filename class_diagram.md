# Habit Tracker — Diagrams

---

## 1. Class Diagram (Core Domain Entities & Services)

```mermaid
classDiagram
    %% ─── Enumerations ───────────────────────────────────────────────────────

    class HabitType {
        <<enumeration>>
        GOOD
        BAD
    }

    class Periodicity {
        <<enumeration>>
        DAILY
        WEEKLY
    }

    %% ─── Domain Models ──────────────────────────────────────────────────────

    class User {
        +int user_id
        +str username
        +str password_hash
        +datetime created_at
        +create(username, password)$ User
        +verify_password(password) bool
        -_hash_password(password, salt)$ str
    }

    class Habit {
        +int habit_id
        +int user_id
        +str name
        +HabitType habit_type
        +Periodicity periodicity
        +str category
        +int target_count
        +datetime created_at
        +bool is_active
        +create(name, habit_type, periodicity, category, user_id, target_count)$ Habit
        +deactivate() None
    }

    class HabitEvent {
        +int event_id
        +int habit_id
        +datetime logged_at
        +int count
        +str note
        +create(habit_id, count, note, logged_at)$ HabitEvent
    }

    %% ─── Storage Layer ──────────────────────────────────────────────────────

    class AbstractStorage {
        <<abstract>>
        +create_user(user) User
        +get_user_by_username(username) User
        +get_user_by_id(user_id) User
        +create_habit(habit) Habit
        +get_habit_by_id(habit_id, user_id) Habit
        +get_habits_by_user(user_id) list~Habit~
        +update_habit(habit) Habit
        +delete_habit(habit_id, user_id) None
        +create_event(event) HabitEvent
        +get_events_by_habit(habit_id) list~HabitEvent~
        +get_events_by_user(user_id) list~HabitEvent~
    }

    class SQLiteStorage {
        -str _db_path
        -Connection _conn
        +__init__(db_path) None
        +close() None
    }

    %% ─── Service Layer ──────────────────────────────────────────────────────

    class UserService {
        -AbstractStorage _storage
        +__init__(storage) None
        +register(username, password) User
        +login(username, password) User
        +get_user_by_id(user_id) User
    }

    class HabitManager {
        -AbstractStorage _storage
        -int _user_id
        +__init__(storage, user_id) None
        +create_habit(name, habit_type, periodicity, category, target_count) Habit
        +get_habits() list~Habit~
        +get_habit(habit_id) Habit
        +edit_habit(habit_id, name, habit_type, periodicity, category, target_count) Habit
        +delete_habit(habit_id) None
        +check_off(habit_id, count, note, logged_at) HabitEvent
        +get_events(habit_id) list~HabitEvent~
        +get_streak(habit_id) int
        +get_longest_streak(habit_id) int
        +get_global_longest_streak() tuple~str, int~
        +get_monthly_counts_for(habit_id) dict~str, int~
        +get_good_vs_bad_summary() dict~str, int~
        +get_completion_rate(habit_id) float
        +get_struggling_habits() list~tuple~
    }

    class ReminderService {
        -AbstractStorage _storage
        -int _user_id
        +__init__(storage, user_id) None
        +get_daily_reminders() list~str~
        +get_missed_habits() list~str~
        +get_streak_celebrations() list~str~
    }

    %% ─── Analytics Module (functional) ─────────────────────────────────────

    class analytics {
        <<module>>
        +pipe(*funcs) Callable
        +filter_by_periodicity(habits, periodicity) list~Habit~
        +filter_by_type(habits, habit_type) list~Habit~
        +calculate_streak(events, periodicity) int
        +calculate_longest_streak(events, periodicity) int
        +get_longest_streak_all(habits, events_by_habit) tuple~str, int~
        +get_monthly_counts(habit, events) dict~str, int~
        +summarise_good_vs_bad(habits, events_by_habit) dict~str, int~
        +calculate_completion_rate(habit, events, since, until) float
        +get_struggling_habits(habits, events_by_habit, since, until, threshold) list
    }

    %% ─── UI Layer ───────────────────────────────────────────────────────────

    class AnalyticsDashboard {
        -HabitManager _manager
        -Console _console
        +__init__(manager, console) None
        +show_habits() None
        +show_streaks() None
        +show_monthly_summary(habit_id) None
        +show_good_vs_bad_summary() dict~str, int~
        +show_completion_rates() None
        +show_struggling_habits() None
    }

    class HabitAppUI {
        -Config _config
        -AbstractStorage _storage
        -Console _console
        -User _current_user
        -HabitManager _manager
        -ReminderService _reminder
        -AnalyticsDashboard _dashboard
        -UserService _user_service
        +__init__(config, storage, console) None
        +run() None
    }

    %% ─── Configuration ──────────────────────────────────────────────────────

    class Config {
        <<dataclass>>
        +str log_level
        +str log_file
        +str log_format
        +str db_path
        +str app_name
        +str app_version
    }

    %% ─── Relationships ──────────────────────────────────────────────────────

    User "1" --> "0..*" Habit          : owns
    Habit "1" --> "0..*" HabitEvent    : records

    Habit ..> HabitType                : uses
    Habit ..> Periodicity              : uses

    SQLiteStorage --|> AbstractStorage  : implements

    UserService    o--> AbstractStorage : injected
    HabitManager   o--> AbstractStorage : injected
    ReminderService o--> AbstractStorage : injected

    HabitManager ..> analytics         : delegates to
    ReminderService ..> analytics      : delegates to

    AnalyticsDashboard o--> HabitManager : injected

    HabitAppUI o--> Config             : injected
    HabitAppUI o--> AbstractStorage    : injected
    HabitAppUI --> UserService         : creates
    HabitAppUI --> HabitManager        : creates on login
    HabitAppUI --> ReminderService     : creates on login
    HabitAppUI --> AnalyticsDashboard  : creates on login
```

---

## 2. Application Workflow Diagram

```mermaid
flowchart TD
    START([App Start]) --> BOOT

    subgraph BOOT["Bootstrap"]
        B1[load_config] --> B2[setup_logging]
        B2 --> B3[SQLiteStorage init\nCreate tables if missing]
        B3 --> B4[seed_database\nCreate demo user +\n30 habits + 4-week data]
    end

    BOOT --> AUTH

    subgraph AUTH["Authentication Loop"]
        A1{Welcome Menu} --> |"[1] Login"| A2[Enter username\n& password]
        A1 --> |"[2] Register"| A3[Enter username\n& password]
        A1 --> |"[0] Quit"| EXIT([Exit])

        A2 --> A4{Credentials\nvalid?}
        A4 --> |Yes| SESSION
        A4 --> |No| A5[Show error] --> A1

        A3 --> A6{Username\navailable?}
        A6 --> |No| A7[Show error] --> A1
        A6 --> |Yes| A8[Create user\nhash password]
        A8 --> A9[seed_user_habits\n30 default habits]
        A9 --> SESSION
    end

    subgraph SESSION["Session Init"]
        S1[Create HabitManager\nfor user_id]
        S2[Create ReminderService\nfor user_id]
        S3[Create AnalyticsDashboard]
        S1 --> S2 --> S3
    end

    SESSION --> REMINDERS

    subgraph REMINDERS["Show Reminders"]
        R1[Daily habits not\ndone yet]
        R2[Streak milestone\ncelebrations]
    end

    REMINDERS --> MENU

    subgraph MENU["Main Menu Loop"]
        M0{Main Menu} --> |"[1] View habits"| V1
        M0 --> |"[2] Check off habit"| C1
        M0 --> |"[3] Log bad habit count"| L1
        M0 --> |"[4] Add habit"| AD1
        M0 --> |"[5] Edit habit"| ED1
        M0 --> |"[6] Delete habit"| DEL1
        M0 --> |"[7] Analytics"| AN1
        M0 --> |"[0] Logout"| LOGOUT

        V1["Show habits table\nwith current streaks"] --> M0

        C1["Select habit\nOptional note"] --> C2[check_off\nhalf count=1] --> M0

        L1["Select habit\nEnter count\nOptional note"] --> L2[check_off\ncount=N] --> M0

        AD1["Enter name,\ntype, periodicity,\ncategory, target"] --> AD2{Name already\nexists?}
        AD2 --> |Yes| AD3[Show error] --> M0
        AD2 --> |No| AD4[create_habit\nPersist to DB] --> M0

        ED1["Select habit\nEnter new field\nvalues"] --> ED2{Name\nconflict?}
        ED2 --> |Yes| ED3[Show error] --> M0
        ED2 --> |No| ED4[edit_habit\nUpdate DB] --> M0

        DEL1["Select habit\nConfirm deletion"] --> DEL2{Confirmed?}
        DEL2 --> |No| M0
        DEL2 --> |Yes| DEL3[delete_habit\nSoft delete] --> M0

        AN1 --> ANALYTICS
    end

    subgraph ANALYTICS["Analytics Dashboard"]
        AN0{Analytics Menu} --> |"[1] Streaks"| AN_S
        AN0 --> |"[2] Completion rates"| AN_C
        AN0 --> |"[3] Good vs bad"| AN_G
        AN0 --> |"[4] Struggling habits"| AN_ST
        AN0 --> |"[5] Monthly summary"| AN_M
        AN0 --> |"[0] Back"| M0

        AN_S["calculate_streak\ncalculate_longest_streak\nfor all habits"] --> AN0
        AN_C["calculate_completion_rate\nlast 28 days per habit"] --> AN0
        AN_G["summarise_good_vs_bad\ntotal completions"] --> AN0
        AN_ST["get_struggling_habits\n<50% completion"] --> AN0
        AN_M["get_monthly_counts\nfor selected habit"] --> AN0
    end

    LOGOUT --> AGAIN{Login again?}
    AGAIN --> |Yes| AUTH
    AGAIN --> |No| EXIT

    %% Styling
    classDef startend fill:#4a9eff,stroke:#2563eb,color:#fff,rx:20
    classDef decision fill:#fbbf24,stroke:#d97706,color:#000
    classDef action fill:#d1fae5,stroke:#10b981,color:#000
    classDef error fill:#fee2e2,stroke:#ef4444,color:#000
    classDef analytics fill:#ede9fe,stroke:#7c3aed,color:#000

    class START,EXIT startend
    class A4,A6,AD2,ED2,DEL2,AGAIN decision
    class A5,A7,AD3,ED3 error
    class AN_S,AN_C,AN_G,AN_ST,AN_M analytics
```
