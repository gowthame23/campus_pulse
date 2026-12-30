# CampusPulse

A complaint system for colleges. Students report problems (a broken fan, a water leak, a safety issue), staff fix them, and admins see what is slow and why.

Built with FastAPI (Python) and React.

## Try it

- App: https://campuspulse-gowtham.vercel.app
- API docs: https://campuspulse-backend-g2us.onrender.com/docs
- Project page: https://gowthame23.github.io/campus_pulse/

The free server sleeps when nobody uses it, so the first load can take about a minute.

Demo logins:

| Role | Email | Password |
| --- | --- | --- |
| Student | student1@campuspulse.edu | Student@123 |
| Coordinator | coordinator1@campuspulse.edu | Coord@123 |
| Warden | warden1@campuspulse.edu | Warden@123 |
| Manager | manager1@campuspulse.edu | Manager@123 |
| Admin | admin@campuspulse.edu | Admin@123 |

The super admin screens exist (they manage colleges), but the super admin login is not public. Its password is set privately with `SUPER_ADMIN_PASSWORD`.

| Student | Coordinator |
| :---: | :---: |
| ![Student home](docs/screenshots/student-dashboard.png) | ![Coordinator home](docs/screenshots/coordinator-dashboard.png) |

![Admin home](docs/screenshots/admin-dashboard.png)

## What it does

- Students raise a complaint, a coordinator picks it up, and the student confirms when it is fixed.
- Every complaint has a deadline based on priority (4 hours for critical, up to 3 days for low). Late ones are escalated automatically.
- Six roles, each with its own screens: student, coordinator, warden, manager, admin and super admin.
- One app serves many colleges, and each college's data is kept separate.
- Lost and found, notices, chat and live notifications.
- Admins can take a backup and restore it.

## How it's built

| Part | Tools |
| --- | --- |
| Frontend | React 19, Vite, Tailwind CSS |
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL in production, SQLite on your laptop |
| Hosting | Vercel (frontend), Render (backend), Neon (PostgreSQL) |
| Tests | pytest, Vitest, Playwright |

```mermaid
flowchart LR
    Browser["React app"] --> API["FastAPI"]
    API --> DB["PostgreSQL or SQLite"]
```

A few choices worth explaining:

- **One codebase, two databases.** The queries were first written for SQLite. Instead of rewriting them all, a small layer (`Backend/storage/db_engine.py`) converts them for PostgreSQL when the app runs on Postgres. So the laptop needs no database setup, and production still runs on a real database server.
- **Each college gets its own space.** On PostgreSQL each college has its own schema. On SQLite each college has its own file.
- **Logins can be cancelled.** After login, the server keeps only a hash of the session token. Logging out or changing your password ends the session right away.
- **Moving to PostgreSQL found real bugs.** SQLite had quietly allowed things like comparing text with numbers. Postgres flagged four such bugs, and all four are fixed.

More detail: [API endpoints and who can use them](docs/API_REFERENCE_AND_PERMISSIONS.md), [database tables](docs/DATABASE_AND_DATA_MODEL.md).

## Run it on your laptop

You need Python 3.11 and Node.js 24. No database install is needed.

```powershell
# Terminal 1: backend
cd Backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # then set DEMO_MODE=true for the demo logins
uvicorn api.main:app --port 8000
```

```powershell
# Terminal 2: frontend
cd Frontend
npm install
npm run dev
```

Open http://localhost:5173. To use PostgreSQL, set `DATABASE_URL` in `Backend/.env`.

Never turn on `DEMO_MODE` on a real server. It creates accounts with known passwords.

## Tests

```powershell
cd Backend
pip install -r requirements-dev.txt
pytest tests -q
```

Last run: 388 passed on SQLite, 387 passed on PostgreSQL 16. The frontend has 32 tests (`npm test`). A browser test opened all 78 pages for all six roles with no errors.

The Postgres test run deletes every table first, so it only runs against a database on your own machine.

## Good to know

- The `analytics/` folder uses made-up (synthetic) data: 50,000 fake complaints across 5 fake colleges. Its numbers show that the method works, not facts about a real college. How to run it: [analytics/README.md](analytics/README.md).
- The lost and found "claim" step is switched off.
- On a laptop, emails are printed in the terminal instead of being sent.

## Timeline

- **Oct 2026:** started, alongside EduAxis.
- **Oct to Nov 2026:** role screens, complaint flow, deadlines, chat, notifications, demo accounts, CI. All of this is on GitHub with its dates.
- **Late Nov to Dec 2026:** PostgreSQL support, the analytics project, smaller backend files and bug fixes. I did this on my laptop and pushed it to GitHub on 28 Dec, split into commits by topic.
