# Hearth: System Architecture & Design Blueprint

## 1. Executive Summary & Vision

**Hearth** is a self-hosted or cloud-deployable family management web application. Designed to be the central operational hub for the household, Hearth provides a unified dashboard for managing chores, reward points, store-specific shopping lists, weekly dinner plans, family calendar integrations, and event countdowns.

## 2. Technology Stack & Infrastructure

### 2.1 Backend

* **Framework:** Python (FastAPI)
* **ORM:** SQLAlchemy with Alembic for database migrations
* **Authentication:** JWT (JSON Web Tokens) with Role-Based Access Control (RBAC)
* **API Architecture:** RESTful API with automated OpenAPI / Swagger documentation (`/docs`)

### 2.2 Frontend

* **Framework:** React (Vite environment)
* **Styling:** Tailwind CSS (mobile-first, tablet-friendly dashboard interface)
* **State Management:** React Query / TanStack Query (for asynchronous state & cache management)

### 2.3 Database

* **Engine:** PostgreSQL 15+
* **Storage Strategy:** Relational schema supporting transactional updates for points, streaks, and list item management.

### 2.4 Containerization & Deployment

* **Containerization:** Docker & Docker Compose (`docker-compose.yml`)
* **Services:**
  1. `frontend` (Node/Vite dev environment or Nginx production build)
  2. `backend` (FastAPI / Uvicorn server)
  3. `db` (PostgreSQL service with persistent volume mounting)
* **Portability:** Can be deployed locally via Docker host (e.g., Raspberry Pi, mini-PC, Unraid) or to cloud environments (e.g., AWS EC2, DigitalOcean).

## 3. Detailed Module Specifications

### Module 1: Chores & Gamification Engine

* **Assignment Modes:**
  * **Direct Assignment:** Chore is bound to a specific family member (`assigned_user_id`).
  * **Pool Chores:** Unassigned tasks listed under an "Available Board" that any family member can claim or complete.
* **Frequency Types:**
  * One-off tasks (disappear upon completion/approval).
  * Recurring tasks (Daily, Weekly, Monthly reset routines).
* **Gamification & Rewards:**
  * **Point System:** Each chore awards a configurable amount of points upon completion.
  * **Streak Multipliers:** Completing recurring chores on consecutive scheduled periods awards bonus points.
  * **Cash Conversion:** Dynamic global/user conversion rate (e.g., $1.00 = 100 points).
  * **Reward Redemptions:** Kids can request payouts or claim parent-defined custom rewards.

### Module 2: Shopping Lists (Store -> List)

* **Multi-List Support:** Named lists dedicated to specific physical vendors or occasions (e.g., "Costco", "Local Grocery", "Christmas", "Birthdays").
* **Collaboration:** Shared access to active lists across all family members.
* **Extensibility (MVP2):** Database structure prepared for household inventory tracking and ingredient mapping.

### Module 3: Dinners for the Week

* **MVP1 (Text Planner):** Day-by-day text entries mapping meals to days of the week (`YYYY-MM-DD`).
* **MVP2 Design Preparation:** Schema prepared to reference a dedicated `recipes` table and automatically populate shopping lists from selected recipes.

### Module 4: Family Calendar & Event Countdowns

* **Google Calendar Integration:** Bi-directional or read-only synchronization via Google Calendar API / Service Account.
* **Event Countdowns:**
  * Automated countdown cards generated from tagged Google Calendar events (e.g., "Vacation", "Holidays").
  * Manual single-event custom countdowns created directly within the application.

### Module 5: Role-Based Access Control (RBAC)

* **Parents:** Full CRUD operations on all modules, ability to approve chores, adjust point balances, cash out balances, and configure global settings.
* **Kids:** Read access to calendars/dinners, ability to view and check off chores, claim pool chores, add/check off items in shopping lists, and view point balance/cash equivalents.

## 4. Data Models & Database Schema

```
+--------------------------------------------------------------------------+
|                                  USERS                                   |
+--------------------------------------------------------------------------+
| id (PK) | username | display_name | role (parent/child) | points_balance |
+--------------------------------------------------------------------------+
                                     |
           +-------------------------+-------------------------+
           | 1:N                                               | 1:N
           v                                                   v
+-----------------------+                            +--------------------+
|        CHORES         |                            |     CHORE_LOGS     |
+-----------------------+                            +--------------------+
| id (PK)               |                            | id (PK)            |
| title                 |                            | chore_id (FK)      |
| description           |                            | user_id (FK)       |
| type (assigned/pool)  |                            | completed_at       |
| frequency             |                            | points_awarded     |
| point_value           |                            | streak_count       |
| assigned_user_id (FK) |                            +--------------------+
+-----------------------+

+------------------------+                           +--------------------+
|     SHOPPING_LISTS     | 1:N                       |   SHOPPING_ITEMS   |
+------------------------+-------------------------->+--------------------+
| id (PK)                |                           | id (PK)            |
| name (Costco, Grocery) |                           | list_id (FK)       |
+------------------------+                           | item_name          |
                                                     | added_by_user (FK) |
                                                     | is_checked         |
                                                     +--------------------+

+-----------------------+                            +--------------------+
|      MEAL_PLANS       |                            |     COUNTDOWNS     |
+-----------------------+                            +--------------------+
| id (PK)               |                            | id (PK)            |
| date                  |                            | title              |
| meal_name             |                            | target_date        |
| notes                 |                            | is_gcal_synced     |
+-----------------------+                            | gcal_event_id      |
                                                     +--------------------+
```

## 5. Development & Deployment Roadmap

### Phase 1: Infrastructure & Core API Setup

* Write `docker-compose.yml` for FastAPI, React, and PostgreSQL containers.
* Configure FastAPI base application with SQLAlchemy database connection pool.
* Setup user authentication and JWT session management.

### Phase 2: Chores & Gamification Logic

* Build REST endpoints for chore creation, assignment, pool claiming, and completion tracking.
* Implement streak calculation logic and points updating functions.
* Create React components for the Chore Dashboard (Kid view vs. Parent view).

### Phase 3: Shopping Lists & Dinner Planner

* Implement CRUD endpoints for lists and list items.
* Build weekly dinner grid interface.
* Connect frontend to backend with real-time/optimistic UI updates.

### Phase 4: Integrations & Polishing

* Configure Google Calendar API worker for fetching upcoming family events.
* Implement custom manual countdown creation logic.
* Apply responsive Tailwind CSS styling targeted for family mobile devices and wall-mounted tablets.