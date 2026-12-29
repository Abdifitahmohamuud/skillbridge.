# SkillBridge

**Share what you know. Learn what you don't.**

SkillBridge is a web-based skill-sharing and knowledge-exchange platform built with **HTML, CSS, JavaScript, Python, Django and PostgreSQL**. Members publish skills they can teach, browse and filter the public board, and send learning requests to each other. Teachers accept, decline or complete requests from their dashboard; learners track and cancel their own requests. Every member can be both a teacher and a learner.

> **Project status:** the application is complete and tested locally against the supplied **Render PostgreSQL** database. It has **not** been deployed as a public web service; deployment files (`Procfile`, `build.sh`, `render.yaml`) are included for that next step.

---

## Quick start after cloning

Anyone who clones this repository can run the project locally in a few minutes. You need **Python 3.12+** (developed on Python 3.14) and a **PostgreSQL** database — the project uses PostgreSQL only and has no SQLite fallback.

1. **Install the dependencies**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1        # Windows PowerShell (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   ```
2. **Create your `.env` file.** Copy `.env.example` to `.env`, then set `DATABASE_URL` to your PostgreSQL connection string (add `?sslmode=require` when connecting to Render from outside). The real `.env` is **not** in this repository because it holds private credentials.
   ```powershell
   Copy-Item .env.example .env          # then edit .env
   ```
   Minimal `.env`:
   ```env
   SECRET_KEY=dev-only-change-me
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1,[::1]
   CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
   DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require
   TIME_ZONE=UTC
   ```
3. **Create the tables and load demo data**
   ```powershell
   python manage.py migrate
   python manage.py seed_demo
   ```
4. **Start the site** and open <http://127.0.0.1:8000/>
   ```powershell
   python manage.py runserver
   ```
5. **Log in** with a demo account from the login page hint, for example `maya` / `SkillBridge2026!` (teacher) or `amina` / `SkillBridge2026!` (learner).

> **No database credentials are committed.** The Render PostgreSQL URL and password live only in the private `.env`. Use your own PostgreSQL database, or ask the project owner for a connection URL. The supplied database is already migrated and seeded, so a fresh clone only needs `runserver`.

---

## 1. Features

| Area | What works |
|---|---|
| **Accounts** | Register with first/last name, username, unique email, role and password; log in with **username or email**; log out (POST only). Password strength meter and show/hide toggle. |
| **Browse skills** | Public board with 9 skills per page, keyword search across title, description, teacher and category, category chips, level and mode filters, four sort orders and pagination. Filtering, searching and paging update **without a full page reload** (fetch + partial template + URL sync). |
| **Skill details** | Full description, session facts, teacher panel with stats, related skills in the same category, three-step "how a request works" guide, and an action card that adapts to the visitor (request / open request / edit own skill). |
| **Add skills** | Authenticated members publish a skill with category, level, mode, duration, availability, location, description and publish toggle. Creating a skill as a "learner" automatically widens the role to "teach and learn". |
| **Manage skills** | Owner-only edit and delete, with published/paused status, per-skill request counts, pause/resume switch in the form, and a confirmation modal before deletion. |
| **Request learning** | Learners pick a date, time and message. The server blocks past dates, dates more than 180 days away, requests on your own skill, paused skills, and duplicate open requests (enforced in the form, the view **and** a PostgreSQL partial unique constraint). |
| **Request workflow** | Teacher: accept, decline, mark completed. Learner: cancel pending or accepted requests. Status transitions are checked server-side and protected with row locks; wrong users receive **403**, wrong states are ignored with a friendly message. |
| **Dashboard** | Personal stats, pending and accepted requests to answer, upcoming sessions, learning requests sent, full history (completed/declined/cancelled), quick links and a profile preview. |
| **Profile** | Update name, email, role, location and bio. |
| **Admin** | Customised Django admin for users, categories, skills (publish/pause actions) and bookings. |
| **Design & accessibility** | Original "swap board" visual identity (cobalt/lime/ink palette, Bricolage Grotesque + DM Sans, bridge motif), responsive from 360 px up, keyboard-friendly menus and modal, visible focus styles, ARIA live regions for toasts and AJAX results, reduced-motion support, self-hosted fonts. |
| **Error handling** | Custom branded 403, 404 and 500 pages. |

---

## 2. Tech stack

| Layer | Technology |
|---|---|
| Markup | HTML5 templates (Django template language) |
| Styling | Hand-written CSS (design tokens, flexbox/grid, 8 modular stylesheets, responsive breakpoints) |
| Interactivity | Vanilla JavaScript (no framework, no build step): AJAX filtering, debounced search, confirmation modal, password tools, character counters, form-mode hints, mobile nav |
| Backend | Python 3.14, Django 6.0.11 |
| Database | PostgreSQL 18.7 (Render), accessed with `psycopg` 3; **no SQLite fallback** |
| Static files | WhiteNoise (compressed static files), self-hosted WOFF2 fonts |
| Server | Gunicorn (production), Django development server (local) |
| Config | `python-dotenv`, `dj-database-url` — secrets live in `.env` (git-ignored) |
| Testing | Django `TestCase` (102 tests against PostgreSQL) + real-Chrome Playwright smoke script |

---

## 3. Screenshots

Selected screenshots live in [`screenshots/`](screenshots/); the short report in [`docs/SkillBridge-Report.pdf`](docs/SkillBridge-Report.pdf) includes them with commentary.

| | |
|---|---|
| ![Home page](screenshots/01-home.png) **Home** | ![Explore skills](screenshots/02-skills.png) **Explore skills** |
| ![Skill detail](screenshots/03-skill-detail.png) **Skill detail** | ![About](screenshots/04-about.png) **About** |
| ![Register](screenshots/05-register.png) **Register** | ![Login](screenshots/06-login.png) **Log in (demo hint)** |
| ![Teacher dashboard](screenshots/07-teacher-dashboard.png) **Teacher dashboard** | ![Manage skills](screenshots/08-manage-skills.png) **Manage skills** |
| ![Add skill](screenshots/09-add-skill.png) **Add skill** | ![Booking page](screenshots/12-booking-page.png) **Request a lesson** |
| ![Mobile home](screenshots/10b-mobile-home-top.png) **Mobile home** | ![Mobile navigation](screenshots/10c-mobile-nav.png) **Mobile navigation** |

---

## 4. Getting started

### Prerequisites

* Python **3.12+** (developed on 3.14.0)
* A PostgreSQL database (the project was built and tested against the supplied Render PostgreSQL instance)
* Git (optional, for version control)
* A modern browser (Chrome tested)

### 1. Clone / open the project

```powershell
cd D:\temb\ahmed
```

### 2. Create a virtual environment and install dependencies

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS/Linux use `python3 -m venv .venv && source .venv/bin/activate`.

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill it in. **Never commit `.env`.**

| Variable | Purpose | Example |
|---|---|---|
| `DATABASE_URL` | **Required.** PostgreSQL connection string. Local dev uses the Render *external* URL; Render hosting uses the *internal* URL. Include `?sslmode=require`. | `postgresql://user:pass@host/db?sslmode=require` |
| `SECRET_KEY` | Django secret key. Use a long random value in production. | `change-me...` |
| `DEBUG` | `True` locally; `False` in production. | `True` |
| `ALLOWED_HOSTS` | Comma-separated hostnames. | `localhost,127.0.0.1,[::1]` |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated origins for HTTPS POSTs. | `http://localhost:8000` |
| `TIME_ZONE` | Display time zone (default `UTC`). | `UTC` |
| `SECURE_SSL_REDIRECT` | Redirect HTTP → HTTPS in production. | `False` locally |
| `SECURE_HSTS_SECONDS` | HSTS lifetime in seconds; `0` disables it. Enable only on an HTTPS-only deployment (e.g. `31536000`). | `0` |
| `DB_CONN_MAX_AGE` | Persistent DB connections in seconds (default `600`). | `600` |
| `RENDER_EXTERNAL_HOSTNAME` | Set automatically by Render; added to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. | `skillbridge.onrender.com` |

Minimal local `.env`:

```env
SECRET_KEY=dev-only-change-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,[::1]
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
DATABASE_URL=postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
TIME_ZONE=UTC
```

### 4. Create tables and load demo data

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
```

`seed_demo` is idempotent and creates **6 categories, 9 members, 13 skills (12 published + 1 paused) and 6 bookings**, including some completed, accepted and declined history so the dashboards look realistic immediately.

### 5. Run the site

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Open <http://127.0.0.1:8000/>.

### Demo accounts

The login page has a collapsible **"Demo accounts"** panel with these credentials, so they are easy to use during a class demo.

| Username | Password | Best for showing |
|---|---|---|
| `amina` | `SkillBridge2026!` | Learner dashboard, requesting and cancelling a lesson |
| `maya` | `SkillBridge2026!` | Teacher dashboard with 3 pending requests, accept/complete, manage skills |
| `tunde` | `SkillBridge2026!` | Another teacher who also has an open learning request |
| `brian`, `sofia`, `daniel`, `leila`, `noah` | `SkillBridge2026!` | Other community members |
| `admin` | `SkillBridgeAdmin2026!` | Django admin at `/admin/` |

> Change or remove these accounts before any real deployment.

---

## 5. Pages and routes

| Route | Name | Description | Access |
|---|---|---|---|
| `/` | `home` | Hero, live stats, how it works, featured skills, categories | Public |
| `/about/` | `about` | Problem/purpose, values, how-it-works flow, FAQ | Public |
| `/register/` | `register` | Create an account | Public (redirects if signed in) |
| `/login/` | `login` | Sign in with username or email; demo hint | Public |
| `POST /logout/` | `logout` | Sign out | Any (POST) |
| `/skills/` | `skills` | Skill board: search, filters, sort, pagination (full page or AJAX partial) | Public |
| `/skills/add/` | `add_skill` | Publish a new skill | Login required |
| `/skills/<slug>/` | `skill_detail` | Skill details, teacher, related skills, request/edit call to action | Public (paused: owner/staff only) |
| `/skills/<slug>/edit/` | `edit_skill` | Edit a skill | Owner only (404 otherwise) |
| `POST /skills/<slug>/delete/` | `delete_skill` | Delete a skill | Owner only (POST) |
| `/skills/<slug>/book/` | `book_skill` | Request a lesson | Login required (not own skill) |
| `/dashboard/` | `dashboard` | Requests to answer, sessions, sent requests, history, stats | Login required |
| `/dashboard/skills/` | `dashboard_skills` | Manage own skills (edit/pause/delete, request counts) | Login required |
| `/dashboard/profile/` | `profile` | Update profile | Login required |
| `POST /bookings/<id>/<action>/` | `booking_action` | `accept`, `decline`, `complete` (teacher) or `cancel` (learner) | Login + role checked |
| `/admin/` | Django admin | Manage users, categories, skills, bookings | Staff only |

`/favicon.ico` redirects to the SVG favicon. Custom handlers are wired for 403, 404 and 500.

---

## 6. Database design

PostgreSQL only. Models live in `core/models.py`; migrations in `core/migrations/`.

```
User (custom, AUTH_USER_MODEL = core.User)
 │ 1
 │
 │ *          *           1
 ├──── Skill ─────────── Category
 │      1
 │      │ *
 │      │            *          1
 │      └──── Booking ─────────── User  (learner)
 │              │ *
 │              └──────────────── User  (teacher)
```

### `User` (extends `AbstractUser`)

`email` (unique), `role` (`learner` / `teacher` / `both`), `bio` (max 500), `location`, `created_at`.
Helpers: `display_name`, `initials`, `avatar_tone`, `skills_shared_count`.

### `Category`

`name` (unique), `slug` (unique, auto-generated), `description`, `icon` (emoji), `tone`.

### `Skill`

`teacher → User` (CASCADE, `related_name="skills_taught"`), `category → Category` (PROTECT), `title`, `slug` (unique, auto), `description` (min 40), `level`, `mode` (`online` / `in_person` / `hybrid`), `duration_minutes` (15–480), `availability`, `location` (required when in-person/hybrid), `is_active`, timestamps.

Constraints/indexes: unique `(teacher, title)`; indexes on `(is_active, -created_at)` and `(category, is_active)`.

### `Booking`

`skill → Skill` (CASCADE), `learner → User` (CASCADE, `bookings_made`), `teacher → User` (CASCADE, `bookings_received`), `preferred_date`, `preferred_time`, `message` (min 15), `status` (`pending`, `accepted`, `declined`, `completed`, `cancelled`), timestamps.

Constraints/indexes: **partial unique constraint** on `(learner, skill)` for `status IN ('pending','accepted')` — "one open request per skill per learner" even under race conditions; indexes on `(teacher, status)` and `(learner, status)`.

### Validation at three layers

1. **HTML/JS** — hints, counters, `novalidate` on forms so server feedback is always demonstrated; client-side checks are only a convenience.
2. **Forms** (`core/forms.py`) — `RegisterForm`, `LoginForm`, `SkillForm`, `BookingForm`, `ProfileForm`: required fields, length limits, email uniqueness, password confirmation and Django password validators, teacher-aware duplicate-title check, location rule, duration bounds, date range, duplicate request rule, ownership-independent profile email check.
3. **Models/database** — field validators, `Skill.clean()` and `Booking.clean()`/`clean_fields()`, unique constraints and the partial unique index. The views also catch `IntegrityError` as a final safety net.

---

## 7. CRUD and request workflow

| Operation | Where |
|---|---|
| **Create** | Register a user; add a skill; send a learning request |
| **Read** | Home, about, skill board (search/filter/sort/paginate), skill detail, dashboards, manage skills |
| **Update** | Edit a skill; update profile; accept/decline/complete/cancel a booking |
| **Delete** | Delete a skill (with confirmation modal; cascades its requests) |

Booking state machine:

```
pending ──accept──▶ accepted ──complete──▶ completed
   │                   │
   ├──decline──▶ declined
   └──cancel───▶ cancelled ◀──cancel── (from accepted)
```

Only the request's teacher can accept/decline/complete; only the learner can cancel. Any other user gets `403`. Invalid transitions leave the record unchanged and show an explanatory message. Actions are POST-only with CSRF protection and run inside `transaction.atomic()` with `select_for_update()`.

---

## 8. Testing

### Automated Django tests

```powershell
.\.venv\Scripts\python.exe manage.py test
```

* **102 tests**, all passing against the PostgreSQL test database (for example `test_skillbridge_3i4n` on the supplied Render instance).
* Tests use a fast password hasher (MD5) **for tests only**; production keeps PBKDF2.
* The database role needs `CREATEDB` so Django can create/destroy the test database (the supplied Render role has it). No SQLite is used.

Test coverage by class (`core/tests.py`):

| Class | What it proves |
|---|---|
| `ModelTests` | User helpers, slug generation, title uniqueness, location/duration validation, category protection, cascades, booking teacher auto-fill, date bounds, self/inactive/duplicate rules enforced by both validation and PostgreSQL constraints |
| `AuthTests` | Registration success, duplicate email (case-insensitive), weak/mismatched passwords, terms, safe `next` redirects, login by username/email, wrong password, login-required redirects, POST-only logout |
| `SkillBrowseTests` | Live stats, public visibility (paused/inactive hidden), pagination, search across title/teacher/category, category/level/mode/combined filters, sorting, AJAX partial-only response, detail page related skills, paused visibility rules, custom 404 |
| `SkillCrudTests` | Login/ownership enforcement, form rendering, create + role promotion, draft creation, location rule, description/availability/duration validation, duplicate title edge cases, edit, stable slugs, delete (405 for GET, 404 for non-owner, cascade) |
| `BookingFlowTests` | Request page/login, create, all validation errors, own/paused/duplicate blocks, rebooking after cancel, every action transition, 403/404/405 cases, teacher and learner dashboard groupings and stats, upcoming sessions |
| `ProfileTests` | Update, email uniqueness, short names, long bio, own email allowed, bio trimming |
| `AdminAndErrorTests` | Admin auth, all model admin pages load, publish/pause actions, custom 404, favicon redirect |

Run one class or test quickly:

```powershell
.\.venv\Scripts\python.exe manage.py test core.tests.BookingFlowTests
.\.venv\Scripts\python.exe manage.py test core.tests.AuthTests.test_login_with_email_is_case_insensitive
```

> Because the test database is on Render (Ohio), a full run takes several minutes; this is network latency, not test timeouts.

### Browser end-to-end verification

During development the site was exercised in **real Chrome** (Playwright, headless) against the local server and Render PostgreSQL. The scripted flow covered:

* empty-submit server validation on register, skill and booking forms;
* password strength meter + show/hide toggle;
* register → dashboard, welcome toast;
* location field state switching with session mode, live character counters;
* add skill → detail → edit → delete (with confirmation modal) and 404 afterwards;
* request creation, teacher accept via modal, completed history for the learner, second request cancelled via modal;
* logout, login as teacher and learner;
* AJAX search ("python" → 1 result), clear search, category chip, page 2 with 3 cards (no full reload), URL sync;
* mobile 390 px layout with no horizontal overflow; mobile menu opens and closes with Escape;
* no uncaught JavaScript errors and no 5xx responses.

The browser runs also produced the screenshots in `screenshots/` and the report.

### Static files and production mode

```powershell
.\.venv\Scripts\python.exe manage.py collectstatic --noinput
```

* `collectstatic` copies the static files into `staticfiles/` (git-ignored) so WhiteNoise can serve them when `DEBUG=False` (143 files copied, 141 post-processed).
* A production-mode smoke test with `DEBUG=False`, `SECURE_SSL_REDIRECT=True` and `SECURE_HSTS_SECONDS=31536000` confirmed: plain HTTP redirects to HTTPS, the home/skills/about/login/register pages return 200 over a trusted proxy header, HSTS and security headers are present, WhiteNoise serves CSS, JavaScript, fonts and the favicon, `/favicon.ico` redirects to the SVG, the custom 404 works, and `/dashboard/` redirects anonymous visitors to `/login/?next=/dashboard/` (16/16 checks).
* `manage.py check --deploy` reports no issues when `DEBUG=False`, `SECURE_SSL_REDIRECT=True` and `SECURE_HSTS_SECONDS=31536000` are set.

### Useful checks

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

---

## 9. Project structure

```
D:\temb\ahmed
├─ manage.py
├─ requirements.txt
├─ Procfile / build.sh / render.yaml    # optional Render deployment
├─ .env.example                         # template for local secrets
├─ .gitignore
├─ skillbridge/                         # Django project settings & root URLs
│  ├─ settings.py  urls.py  wsgi.py  asgi.py
├─ core/                                # single app with all business logic
│  ├─ models.py  forms.py  views.py  urls.py  admin.py
│  ├─ context_processors.py  utils.py
│  ├─ migrations/0001_initial.py
│  ├─ management/commands/seed_demo.py
│  └─ tests.py                          # 102 automated tests
├─ templates/
│  ├─ base.html  403.html  404.html  500.html
│  ├─ partials/   header, footer, icon sprite, toasts, modal, form field, skill card/grid
│  └─ core/       home, about, register, login, skills_list, skill_detail,
│                 skill_form, booking_form, dashboard, dashboard_skills, profile
├─ static/
│  ├─ css/        styles.css (imports base, home, about-auth, board, detail, forms, dashboard, responsive)
│  ├─ js/app.js   # all client-side behaviour
│  ├─ fonts/      bricolage-grotesque-latin.woff2, dm-sans-latin.woff2
│  └─ img/        favicon.svg
├─ screenshots/                         # PNG screenshots used in the report
└─ docs/
   ├─ PROPOSAL.md  SkillBridge-Proposal.pdf
   ├─ REPORT.md    SkillBridge-Report.pdf
   ├─ report.html / proposal.html       # generated print sources
   └─ build_docs_pdf.py                 # regenerates HTML + PDF (needs `markdown` + Chrome)
```

---

## 10. Deployment notes (Render)

The supplied Render PostgreSQL database is already migrated and seeded. The site itself is **not yet deployed**; these files are ready for that step:

* `build.sh` – installs requirements, runs `collectstatic`, runs `migrate`.
* `Procfile` / `render.yaml` – Gunicorn start command, health check `/`, production environment variables.
* `settings.py` – WhiteNoise static serving, `dj-database-url`, proxy SSL header, secure cookie defaults when `DEBUG=False`, automatic host/CSRF trust for `RENDER_EXTERNAL_HOSTNAME`.

To deploy:

1. Push the repository to GitHub (`.env` is ignored).
2. In Render: **New → Web Service** (or Blueprint with `render.yaml`), runtime Python, build `./build.sh`, start `gunicorn skillbridge.wsgi:application --bind 0.0.0.0:$PORT`.
3. Environment: `DATABASE_URL` = the database's **internal** connection URL with `?sslmode=require` (external URL works too), a strong `SECRET_KEY`, `DEBUG=False`, `SECURE_SSL_REDIRECT=True`, `SECURE_HSTS_SECONDS=31536000`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`. `ALLOWED_HOSTS` and CSRF origins are extended automatically from `RENDER_EXTERNAL_HOSTNAME`, or set them explicitly.
4. Deploy, then run `python manage.py seed_demo` once from the Render shell (or create your own admin with `createsuperuser`) and change the demo passwords.

Because `build.sh` runs `migrate` on every deploy, new migrations apply automatically. Static files are compressed and served by WhiteNoise; no separate CDN is required.

---

## 11. Deliverables

| Deliverable | Location |
|---|---|
| Working website + source code | this repository |
| Short proposal (PDF + Markdown) | [`docs/SkillBridge-Proposal.pdf`](docs/SkillBridge-Proposal.pdf), [`docs/PROPOSAL.md`](docs/PROPOSAL.md) |
| Short report (PDF + Markdown) | [`docs/SkillBridge-Report.pdf`](docs/SkillBridge-Report.pdf), [`docs/REPORT.md`](docs/REPORT.md) |
| Screenshots | [`screenshots/`](screenshots/) |
| Automated tests | [`core/tests.py`](core/tests.py) |

### Group members

Group member names and registration numbers were **not supplied** when this project was generated. Fill them in below and in the proposal/report before submitting:

| Role | Name | Registration number | Main contributions (template) |
|---|---|---|---|
| Member 1 | `[Full name]` | `[Reg. no.]` | Proposal, models/forms, authentication |
| Member 2 | `[Full name]` | `[Reg. no.]` | Views, CRUD, booking workflow |
| Member 3 | `[Full name]` | `[Reg. no.]` | Frontend design, JavaScript, responsive layout |
| Member 4 | `[Full name]` | `[Reg. no.]` | Testing, screenshots, report, demo |

---

## 12. Limitations and future work

* Email notifications are not sent; the email backend is the console backend. In-app dashboard updates are instant after each action.
* No real-time chat, video-call integration, file uploads or payments are included.
* Avatars are generated from initials; there is no image upload for profile photos.
* Members cannot message each other before a request is accepted; coordination happens through the request message and date/time.
* Time zone handling uses a single `TIME_ZONE` setting for everyone.
* Possible extensions: email reminders, in-app messaging, calendar export, ratings after completed sessions, saved/favourite skills, password reset emails (templates would need an SMTP provider).

---

## 13. Notes on academic integrity and the proposal

* The project brief expected a proposal to be approved before development. No approval record was supplied with the request, so this repository does **not** claim that approval happened; if your course requires it, submit `docs/SkillBridge-Proposal.pdf` for approval and adjust the implementation if your lecturer requires changes.
* All demo data, reviews/stats and names are fictional seed data. No fake testimonials are used on the site; all numbers on the home and about pages come from live database queries.
