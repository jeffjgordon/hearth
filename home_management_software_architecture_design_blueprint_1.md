# Hearth: System Architecture & Design Blueprint

> A living document: what is built, how it works, and what comes next.
> Last updated: 2026-11-06.

## 1. Vision

Hearth is a self-hosted family management web app. It is the household's shared dashboard for chores and points, rewards, the family calendar, a rotating Saturday dinner pick, and (next) shopping lists. It runs on a home network with Docker Compose and is designed for phones and a wall-mounted tablet.

## 2. Status

| Area | Status | Notes |
|---|---|---|
| Chores & points | Built | Assigned and pool chores; one-off, daily, weekly, repeatable; points computed on the server |
| Streak bonus | Built | Per person; daily or weekly; thresholds are constants in one file |
| Rewards & approvals | Built | Kids request, adults approve or deny |
| Family calendar | Built | Month, week, agenda; add, edit, delete events |
| Saturday dinner rotation | Built | Rotation, covering a Saturday, settings panel, dashboard card |
| Shopping lists | Next | Section 5.5 |
| Manage UI (edit/delete everywhere) | Planned | Section 5.6 |
| Weekly dinner planner | Planned | Section 5.7 |
| Countdowns & Google Calendar sync | Planned | Section 5.8 |
| Auth & RBAC | Deferred | Home network only for now. The PIN is a UI gate, not security |
| Migrations (Alembic) | In progress | Baseline pending |
| Automated tests | In progress | Service tests and API tests |

## 2.1 What changed from the original blueprint

| Original plan | What exists | Why |
|---|---|---|
| React + Vite + TanStack Query | Alpine.js 3 + Tailwind (CDN), no build step, served by nginx | Family-scale UI; nothing to compile. Stores and components map cleanly to React if the UI ever outgrows this |
| Alembic migrations | `create_all` so far; Alembic being adopted | Section 9 |
| JWT + RBAC | Deferred | Not needed on a home network; revisit before exposing Hearth outside it |
| Roles `parent` / `child` | Roles `adult` / `child` | Matches the UI |
| PostgreSQL 15+ | PostgreSQL 16 | |

## 3. Technology stack (as built)

* **Backend:** Python 3.12, FastAPI, SQLAlchemy 2 (typed `Mapped` models), Pydantic v2, managed with `uv`
* **Database:** PostgreSQL 16
* **Frontend:** Alpine.js 3 (ES modules through an import map), Tailwind CSS (CDN), FullCalendar 6, canvas-confetti. No bundler
* **Containers:** Docker Compose with three services
  * `db`: postgres:16-alpine with a persistent volume
  * `backend`: Uvicorn with `--reload`, `./backend` bind-mounted, port 8000
  * `frontend`: nginx serving `./frontend` as static files, port 3000
* **Portability:** runs on any Docker host (mini-PC, Raspberry Pi, Unraid)

## 4. Architecture

### 4.1 Repository layout

```
hearth/
  docker-compose.yml
  db/init.sql
  backend/
    app/
      main.py          app, CORS, request logging, routers
      core/            database, logger, exception handlers
      models/          SQLAlchemy models
      schemas/         Pydantic request and response models
      routers/         HTTP endpoints, kept thin
      services/        business rules as pure functions (no DB access)
    alembic/           migrations
    tests/
  frontend/
    index.html         shell: header, nav, include slots
    css/app.css        plain CSS (animations, FullCalendar dark theme)
    js/                main.js, api.js, stores, one component per tab
    partials/          one HTML file per tab or modal
```

### 4.2 Backend principles

* **Routers are thin.** They load data, call a service, save, and return.
* **Rules live in `services/` as pure functions** (no DB, no clock reads inside the rules where avoidable), so they are easy to test. Chore rules are in `services/chores.py` and dinner rotation rules in `services/dinner.py`.
* **The server decides.** Points, streaks, limits, and "who picks dinner" are computed on the server. The browser sends intent only (for example, `{ "user_id": 3 }` to complete a chore).
* **Rule violations return 409** with a readable `detail`. Missing things return 404. Bad input returns 422.

### 4.3 Frontend principles

* `index.html` is a shell. Each tab and modal is a partial loaded into a `data-include` slot before Alpine starts.
* **Stores** hold shared state: `family` (users, active profile, PIN switching) and `approvals` (queue and pending count).
* **Components** are registered with `Alpine.data(name)` and used with `x-data="name"`. The registered name must match the partial exactly.
* **Custom events** tie components together without coupling them (`open-add-user`, `dinner-changed`).
* **No business rules in the browser.** For example, the chore list endpoint returns `next_points` and `can_complete`, and the UI just displays them.
* Shared Tailwind classes (`.input`, `.label`, `.tab`) live in an inline `text/tailwindcss` block in `index.html`; everything else is in `css/app.css`.

### 4.4 API address

The frontend derives the API address from the page address (same host, port 8000), so phones and tablets on the LAN work without configuration. If Hearth later sits behind a reverse proxy on one port, switch to a relative `/api` path.

### 4.5 Time

* Database timestamps are UTC.
* "Today" and "this week" are computed in `America/New_York` (`TZ` in `services/chores.py`). Weeks start on Monday (`WEEK_STARTS_ON`).
* Dinner dates are plain dates (no time zone).

## 5. Modules

### 5.1 Chores & gamification (built)

* **Assignment:** `assigned` (bound to one person) or `pool` (anyone can complete it).
* **Frequencies**

  | Frequency | After it is completed |
  |---|---|
  | `one-off` | Hidden for good |
  | `daily` | Hidden until the next day |
  | `weekly` | Hidden until the next calendar week |
  | `repeatable` | Always listed. Optional `daily_limit` per person per day (blank = unlimited) |
  | `monthly` | Reserved; not implemented |

* **Points:** each chore has a `point_value`. The server computes the award and ignores any points or streak the browser sends. Completing a chore that is already done, or past its daily limit, returns 409.
* **Streak bonus:** per person, per chore. Consecutive days for daily chores, consecutive weeks for weekly chores. From the 3rd in a row, completions earn +15%, rounded up. A missed day (or week) resets the streak. The streak is derived from `chore_logs.completed_at`, never stored as a counter. `STREAK_BONUS_AFTER` and `STREAK_BONUS_PERCENT` are constants in `services/chores.py`.
* **Display:** the chore list is personalized with `GET /chores/?user_id=`. Each chore carries `streak_count` (the 🔥 badge), `next_points` (shows the upcoming bonus), `completions_today`, and `can_complete`.

### 5.2 Rewards & approvals (built)

Adults maintain a reward catalog. A person requests a reward with their points; an adult approves or denies it from the Approvals tab. The nav shows the pending count.

### 5.3 Family calendar (built)

Events have a title, description, start, end, and color. FullCalendar fetches events and dinner picks as two event sources and refreshes them together. Clicking an event edits it in the side form; clicking a dinner chip opens the pick editor.

### 5.4 Saturday dinner rotation (built)

A recurring Saturday event whose pick cycles through the family.

* **Rotation versions:** `dinner_rotations` rows say "from this Saturday on, this is the order." Changing the order inserts a new version, so past Saturdays never change.
* **Computed, not generated:** the pick for any Saturday is calculated, so the calendar can scroll anywhere and no background job exists.
* **Covering:** when someone can't pick, another person covers that Saturday (a row in `dinner_overrides`). The skipped person's turn moves to the next Saturday and everyone after shifts one week. In code: position = weeks since the version started, minus the covers before that date.
* **Back to rotation:** choosing the scheduled person for a covered Saturday removes the cover.
* **UI:** violet chips on the calendar, a pick editor, a rotation settings panel (reorder, add, remove, start date), and a "this Saturday" card on the dashboard.
* **Endpoints:** `GET /dinner/?start=&end=`, `GET` and `POST /dinner/rotation`, `PUT` and `DELETE /dinner/{date}`.

### 5.5 Shopping lists (next)

* Named lists per store or occasion (Costco, Local Grocery, Christmas), shared by the family.
* Items have a name, who added them, and a checked state. Check-off by anyone.
* **UI:** a Shopping tab with a list selector, quick add, check-off, and "clear checked".
* **Endpoints:** list CRUD and item CRUD under `/shopping/`.
* **MVP2:** inventory tracking and ingredient mapping from recipes.

### 5.6 Manage UI: edit and delete (planned)

* Every screen that creates things (chores, rewards, events, shopping lists and items) gets edit and delete controls. The API already supports `PUT` and `DELETE` for chores and events.
* **Archive, don't delete, where history matters.** Chores have logs and rewards have requests, and the chore model cascades deletes to its logs. Deleting would erase history and streaks, so chores and rewards get an `is_archived` flag. Events and shopping items are deleted for real.
* **Shared pattern:** a single confirm step and one consistent edit form per entity. Controls are shown to adult profiles only (a UI convenience until auth exists).

### 5.7 Weekly dinner planner (planned)

Text entries mapping meals to dates (`meal_plans`), shown beside the Saturday pick. MVP2: a `recipes` table that fills shopping lists automatically.

### 5.8 Countdowns & Google Calendar (planned)

Manual countdown cards, plus countdowns generated from tagged Google Calendar events. Google sync is read-only to start, through a service account.

### 5.9 Auth & RBAC (deferred)

* Roles: `adult` (full control, approvals, settings) and `child` (complete chores, request rewards, add to lists, read calendar).
* Today the API trusts the caller, and the PIN modal only gates the UI. **Do not expose Hearth beyond the home network until this is built.**
* Target design: selecting a profile (PIN for adults) makes the server issue a short-lived token carrying the role. Adult-only endpoints check it.

## 6. Data model

Relationships: a user has many chore logs, redemption requests, and (optionally) assigned chores. A chore has many logs. A reward has many requests. Rotations and overrides refer to users by id.

**users**: `id`, `username`, `name`, `role` (`adult` or `child`), `points_balance`, `cash_earned`, `pin_code` (adults)

**chores**: `id`, `title`, `description`, `chore_type` (`assigned` or `pool`), `frequency`, `point_value`, `assigned_user_id` (FK), `last_completed_at` (UTC), `daily_limit` (repeatable only; null = unlimited)

**chore_logs**: `id`, `chore_id` (FK), `user_id` (FK), `completed_at` (UTC), `points_awarded`, `streak_count` (snapshot at completion; streaks are derived from `completed_at`)

**rewards**: `id`, `title`, `description`, `point_cost`

**reward requests**: `id`, `reward_id` (FK), `user_id` (FK), `status` (`pending`, `approved`, `denied`), `requested_at`, reviewer

**events**: `id`, `title`, `description`, `start_time`, `end_time`, `color`

**dinner_rotations**: `id`, `starts_on` (a Saturday, unique), `user_order` (JSON list of user ids; the first picks on `starts_on`)

**dinner_overrides**: `day` (a Saturday, primary key), `user_id` (FK)

Planned:

**shopping_lists**: `id`, `name`
**shopping_items**: `id`, `list_id` (FK), `item_name`, `added_by_user_id` (FK), `is_checked`
**meal_plans**: `id`, `date`, `meal_name`, `notes`
**countdowns**: `id`, `title`, `target_date`, `is_gcal_synced`, `gcal_event_id`
**recipes** (MVP2)

Also planned: `is_archived` on `chores` and `rewards` (section 5.6).

## 7. API overview

| Area | Endpoints |
|---|---|
| Users | `GET` and `POST /users/`, `POST /users/{id}/verify-pin` |
| Chores | `GET` and `POST /chores/` (`GET` accepts `user_id`), `GET`, `PUT`, `DELETE /chores/{id}`, `POST /chores/{id}/complete` |
| Rewards | `GET` and `POST /rewards/`, `POST /rewards/request`, `GET /rewards/requests`, `PATCH /rewards/requests/{id}` |
| Events | `GET` and `POST /events/`, `PUT` and `DELETE /events/{id}` |
| Dinner | `GET /dinner/?start=&end=`, `GET` and `POST /dinner/rotation`, `PUT` and `DELETE /dinner/{date}` |
| Misc | `GET /health`, `GET /db-test`, interactive docs at `/docs` |

## 8. Testing

* **Service tests** (`tests/test_chores.py`, `tests/test_dinner.py`): pure rules, no database. These cover streaks, bonus rounding, day and week boundaries, and the rotation math.
* **API tests** (`tests/test_*_api.py`): a FastAPI `TestClient` against an in-memory SQLite database, with the `get_db` dependency overridden. These cover the rules end to end.
* **Rule of thumb:** every new endpoint ships with API tests, every new rule ships with a service test, and every bug fix starts with a failing test.
* Run: `docker compose exec backend uv run pytest -q`.

## 9. Migrations

* Alembic is the only way the schema changes. `create_all` is removed from startup.
* The backend container runs `alembic upgrade head` before starting Uvicorn, so a fresh machine builds the whole schema.
* **Workflow:** change a model, run `alembic revision --autogenerate -m "..."`, read the generated file (autogenerate shows renames as drop plus add, and drops tables whose models aren't imported), apply it, and commit the migration with the code.

## 10. Development workflow

```bash
docker compose up -d                                   # start everything
docker compose exec backend uv run pytest -q           # tests
docker compose exec backend uv run alembic upgrade head
docker compose logs backend --tail 100                 # backend logs
```

Frontend files are bind-mounted into nginx, so edits show after a reload. If a change doesn't appear, the browser is serving a cached copy. Disable cache in DevTools, or use the dev nginx config that sends `Cache-Control: no-store`.

## 11. Roadmap

1. **Foundations:** API address fix, Alembic baseline, test harness with API tests. *(in progress)*
2. **Shopping lists:** tables, endpoints, tests, and a Shopping tab.
3. **Manage UI:** edit and delete everywhere, with archive for chores and rewards.
4. **Weekly dinner planner:** text planner beside the Saturday pick.
5. **Countdowns and Google Calendar sync.**
6. **Auth and hardening:** JWT with roles, a restricted CORS list, a real Tailwind build, and a reverse proxy with HTTPS. Required before any access from outside the home network.
7. **Later:** monthly chores, a setting for the first day of the week, timed refresh for wall tablets, a "where did we go?" history for Saturday dinners, recipes and inventory (MVP2).

## 12. Open items

* The rewards and users routers have not been re-reviewed since the first version: confirm point deduction on approval, role checks, and that PINs are stored hashed.
* Cash conversion (points to dollars) and cash-out are in the original spec but not verified in the app; the leaderboard shows `cash_earned` only.
* Parent approval of chore completions (spec) is not built; completions award points immediately.
* The schema default for `point_value` is 100 while the form defaults to 10.
* Validation errors (422) show as "[object Object]" in alerts.
* `monthly` chores are not hidden after completion; the UI doesn't offer monthly.
* `db/init.sql` should not create tables once Alembic owns the schema.
