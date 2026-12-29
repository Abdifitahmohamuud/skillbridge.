# SkillBridge — Project Report

**A web-based skill-sharing and knowledge-exchange platform built with Django and PostgreSQL**

| | |
|---|---|
| **Course / unit** | `[Course code and title]` |
| **Lecturer** | `[Lecturer name]` |
| **Group members** | `[Member 1 — Full name, Registration number]`<br>`[Member 2 — Full name, Registration number]`<br>`[Member 3 — Full name, Registration number]`<br>`[Member 4 — Full name, Registration number]` |
| **Date / submission** | December 2026 |
| **Technology stack** | HTML, CSS, JavaScript, Python, Django 6.0.11, PostgreSQL 18.7 |
| **Repository** | `D:\temb\ahmed` |

> **Abstract.** SkillBridge is a complete database-driven web application that lets people share practical skills and request short one-to-one learning sessions from each other. Members register, publish skills with clear session details, search and filter a public board, and send learning requests with a preferred date, time and goal. Teachers accept, decline or complete requests from a dashboard, while learners track and cancel their own. The site is built with Django templates, hand-written CSS and vanilla JavaScript on the front end, with all data stored in PostgreSQL. It demonstrates full CRUD, layered server-side validation, role-based access control, JavaScript-enhanced live filtering and a distinctive responsive interface. A suite of 102 automated tests and a scripted real-Chrome walkthrough verify the application against the PostgreSQL database.

---

## 1. Introduction and Problem Statement

Universities and communities are full of people with useful, practical skills: a student who automates spreadsheet reports, a neighbour who repairs bicycles, a classmate who paints watercolour postcards, someone who has learned to interview confidently. Yet finding a person who can teach one of those skills at a convenient time remains surprisingly hard.

Existing alternatives each miss something. Formal classes are structured but costly and slow. Video tutorials are cheap but passive: the learner cannot ask questions or agree on a session. Social-media groups and messaging apps are informal but unstructured — requests get buried, there is no reliable record of who promised to teach whom, and nothing tracks whether a session happened.

**SkillBridge** fills the gap between informal word of mouth and formal coursework. A member lists a skill in a few minutes; a learner searches the board, reads a clear skill page and sends a structured request; both sides see the request through a small, explicit workflow. The design is deliberately lightweight: it asks for a date, a time and a short message rather than payments, video calls or long applications.

## 2. Purpose and Objectives

The purpose is to design, build, test and document a working web platform for peer-to-peer skill exchange. The specific objectives were:

1. Design a normalised relational database with at least two related models and implement it in **PostgreSQL**.
2. Provide **registration and login** with strong server-side validation and secure password storage.
3. Let members **publish, browse, search, filter, edit and delete** skills, with each member able to manage only their own listings.
4. Let learners **request** a skill and let teachers **respond**, with a status workflow that prevents invalid or duplicated requests.
5. Give every member a **dashboard** that brings received requests, sent requests, upcoming sessions and history into one place.
6. Deliver a **responsive, accessible and visually distinctive** interface using HTML, CSS and JavaScript.
7. Verify the system with **automated tests and a browser-based end-to-end walkthrough**, and produce a short report, proposal and screenshots.

All seven objectives were met.

## 3. Target Users and Use Cases

| User group | Typical use case |
|---|---|
| **Student teachers** | "I can help with Python automation. I publish a skill, receive two requests, accept one for Saturday morning and mark it completed afterwards." |
| **Student learners** | "I need to present my project confidently. I filter by Study & Career, open *Interview storytelling*, read the format and send a request with a suggested time and my goal." |
| **Community members** | "I bake bread and want to learn basic bike repair. I register and use SkillBridge for occasional skill swaps." |
| **Administrators / lecturers** | "I sign in to the admin site to review categories, pause an inappropriate skill or inspect the requests." |

The role chosen at registration (*mostly learn*, *mostly teach* or *teach and learn*) only shapes the member's dashboard emphasis. Any member may teach and learn; publishing a first skill as a learner quietly widens the role to *teach and learn*.

## 4. Technology Stack

| Layer | Choice | Reason |
|---|---|---|
| Markup | **HTML5** with Django templates | Server-rendered pages are fast, indexable and work even if JavaScript fails |
| Styling | **Hand-written CSS** (design tokens, eight modules) | Precise control over an original visual identity; no heavy framework to override |
| Behaviour | **Vanilla JavaScript** | Live filtering, confirmation modal, counters, password tools and mobile navigation without a build step |
| Backend | **Python 3.14 + Django 6.0.11** | Batteries-included ORM, authentication, forms, admin and security defaults |
| Database | **PostgreSQL 18.7 (Render)** via `psycopg` 3 | Required by the brief; supports partial unique constraints, row locks and transactional integrity. SQLite and MongoDB are not used |
| Static files | **WhiteNoise** | Efficient compressed static serving from the web process on Render |
| Config | `python-dotenv`, `dj-database-url` | One `DATABASE_URL` drives every environment; secrets stay out of Git |
| Testing | Django `TestCase`, **Playwright** with real Chrome | 102 database-backed tests plus browser verification of dynamic behaviour |

**Why PostgreSQL matters here.** Two rules are enforced by the database itself, not only by Python code: unique skill titles per teacher, and *at most one open request per learner per skill*, expressed as a partial unique constraint over the `pending` and `accepted` statuses. Row-level locking (`select_for_update`) inside a transaction protects status changes.

## 5. System Design

### 5.1 Architecture

SkillBridge follows Django's model–template–view flow in a single project (`skillbridge`) with one app (`core`):

```
Browser (HTML + CSS + vanilla JS)
        │  HTTP GET/POST (+ AJAX fetch for /skills/ filters)
        ▼
Django URLs → Views → Forms (validation) → Models (ORM) → PostgreSQL (Render)
        │                                   │
        └──────── Templates (base + page + partials: header, footer, toasts, modal)
```

* **URLs** (`core/urls.py`) map clean, readable paths such as `/skills/<slug>/` and `/dashboard/`. Slugs are generated automatically from titles and kept unique.
* **Views** (`core/views.py`) handle public pages, authentication, skill CRUD, booking creation, dashboards and the booking action endpoint. Pages that change state use POST with CSRF tokens; destructive or status actions are POST-only.
* **Templates** share `base.html` (header, footer, icon sprite, toast region, confirmation modal). The skills results live in `partials/skill_grid.html`, which the same view can render alone for AJAX requests.
* **Static files** are self-hosted: two WOFF2 fonts (Bricolage Grotesque for display, DM Sans for body), an SVG icon sprite, `static/js/app.js` and an `@import` chain of CSS modules.
* **Environment**: `.env` (git-ignored) provides `DATABASE_URL`, `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, CSRF origins and time zone.

### 5.2 Database models and relationships

```
        User 1 ──────── * Skill * ──────── 1 Category
                         │ 1
                         │
                         │ *
        User (teacher) 1 ── * Booking * ── 1 User (learner)
```

| Model | Key fields | Relationships and rules |
|---|---|---|
| **User** (custom, `AUTH_USER_MODEL`) | `username`, `email` (unique), `password` hash, `first_name`, `last_name`, `role`, `location`, `bio` (≤500), `created_at` | One user teaches many skills (`skills_taught`) and makes/receives many bookings (`bookings_made`, `bookings_received`). Computed helpers: `display_name`, `initials`, `avatar_tone`, `skills_shared_count` |
| **Category** | `name` (unique), `slug` (unique), `description`, `icon` (emoji), `tone` | One category groups many skills. `PROTECT` prevents deleting a category that still has skills |
| **Skill** | `title`, `slug` (unique), `description` (≥40 chars), `level` (beginner / intermediate / advanced), `mode` (online / in person / hybrid), `duration_minutes` (15–480), `availability`, `location`, `is_active`, timestamps | `teacher → User` (CASCADE); `category → Category` (PROTECT). Unique `(teacher, title)`. In-person and hybrid skills require a location. Indexed on `(is_active, -created_at)` and `(category, is_active)` |
| **Booking** | `preferred_date`, `preferred_time`, `message` (≥15 chars), `status` (pending / accepted / declined / completed / cancelled), timestamps | `skill → Skill` (CASCADE), `learner → User`, `teacher → User`. Partial unique constraint `(learner, skill)` for open statuses. Indexed on `(teacher, status)` and `(learner, status)` |

The schema is created by a single migration, `core/migrations/0001_initial.py`, generated and applied against PostgreSQL.

### 5.3 Routes and pages

| Page group | Routes |
|---|---|
| Public | `/` (Home), `/about/` (About), `/skills/` (Explore skills + AJAX partial), `/skills/<slug>/` (Skill detail) |
| Accounts | `/register/`, `/login/`, `POST /logout/` |
| Member (login required) | `/skills/add/`, `/skills/<slug>/edit/` (owner), `POST /skills/<slug>/delete/` (owner), `/skills/<slug>/book/`, `/dashboard/`, `/dashboard/skills/`, `/dashboard/profile/`, `POST /bookings/<id>/accept|decline|complete|cancel/` |
| Admin / errors | `/admin/` (staff), custom 403, 404 and 500 pages, `/favicon.ico` redirect |

### 5.4 Data access and query patterns

Views use `select_related` to fetch teachers and categories with skills and bookings in a single query, and `annotate(Count(...))` for per-skill request counters and category skill counts. The dashboard splits received requests into pending, accepted (sorted by date/time), and history, and sent requests into open and closed, so templates stay simple and free of hidden queries. All public listings filter on `is_active=True` and `teacher__is_active=True`, which hides paused skills and skills of deactivated members everywhere — including search, category counts and home-page statistics.

## 6. Features Implemented

### 6.1 Registration, login and sessions

* **Registration** collects first name, last name, username, email, role, password twice and agreement to a community promise. The server checks required fields, minimum name length, email format, case-insensitive email uniqueness, Django's four password validators and matching passwords. Emails are stored lower-case.
* **Login** accepts either username or email: if the identifier contains `@`, the form resolves it to the matching account's username and authenticates. Error messages do not reveal whether the account exists.
* **Remember me** keeps the session for two weeks; otherwise it expires when the browser closes.
* **Safe redirects**: a `next` parameter is honoured only when it points to the same host (open-redirect protection).
* **Logout** is POST-only with CSRF protection.

### 6.2 Browsing, search and live filtering

The board at `/skills/` shows published skills nine per page. It supports free-text search (title, description, teacher name/username and category name), category chips with counts, level and mode filters, four sort orders (newest, title A–Z, shortest, longest) and pagination. Invalid filter values are ignored rather than causing errors.

With JavaScript enabled, the filter form is intercepted: after a 260 ms debounce on typing, `fetch` requests the same URL with `X-Requested-With: XMLHttpRequest`. The view detects the header and returns only `partials/skill_grid.html`. The page parses the response with `DOMParser`, replaces the results region, updates the URL with `history.replaceState` and keeps pagination links working without reloads (delegated click handler). `AbortController` cancels superseded requests, and a stale-request token prevents loading indicators from being cleared early. If anything fails, the script falls back to a normal page navigation — and with JavaScript disabled the form works as a standard GET form.

### 6.3 Skill CRUD and ownership

Adding, editing and deleting skills require login. Editing and deleting fetch the skill with `slug=..., teacher=request.user`, so another member's skill simply returns **404** rather than leaking its existence. Deletion is POST-only and guarded by a confirmation modal that names the skill. Deleting a skill cascades its bookings. Slugs stay stable when a title is edited so that existing links keep working.

### 6.4 Requesting a lesson and the booking workflow

The request page shows the skill and teacher beside a form with preferred date, start time and a message. Server-side validation blocks past dates, dates more than 180 days ahead, messages shorter than 15 characters, own skills, paused skills and duplicate open requests.

Status changes go through `POST /bookings/<id>/<action>/`:

```
pending ──accept──▶ accepted ──complete──▶ completed
   │                   │
   ├──decline──▶ declined
   └──cancel───▶ cancelled ◀──cancel── (from accepted)
```

The endpoint checks that the action is known, locks the booking row inside a transaction, verifies the user's role (teacher for accept/decline/complete, learner for cancel), and confirms the current status allows the transition. Wrong users receive **403**; wrong states leave the booking untouched and show an explanatory toast.

### 6.5 Dashboards and profile

The dashboard gives each member live counters, pending requests to answer (also shown as a badge in the header), accepted sessions sorted by date, upcoming sessions (accepted requests in the future), sent requests and history. Completed sessions appear in both the teacher's and learner's history and feed the "completed sessions" statistic on the dashboard and teacher panel. The *Manage skills* page lists every owned skill with published/paused state and request counts. The profile page edits name, email, role, location and bio.

### 6.6 Admin

Django admin is configured for all four models. The custom user admin includes the SkillBridge profile fields and a matching add form; the skill admin lists filters, search, date hierarchy and bulk **publish/pause** actions; category and booking admins show helpful counts and related records.

### 6.7 Interface design and accessibility

The visual identity is a **"skill swap board"**: an ink/cobalt/lime palette, paper-white surfaces, thick outlines and offset shadows, ticket-like category stamps and pinned swap cards, with a bridge-arc logo motif repeated across the home hero and empty states. Fonts, icons and illustrations are all local — no third-party requests.

Accessibility and responsiveness were built in: semantic landmarks, a skip link, labelled form controls with inline errors and `aria-describedby`, a keyboard-accessible confirmation modal with focus trap and focus restore, `aria-live` regions for toasts and AJAX results, Escape-to-close menus, visible focus rings, reduced-motion support and breakpoints from 1120 px down to 380 px. A single test run at 1440 px and 390 px showed no horizontal overflow on any page.

## 7. CRUD and Validation Evidence

| Requirement | Create | Read | Update | Delete |
|---|---|---|---|---|
| **User / profile** | `/register/` | Profile shown in header, dashboard and teacher panel | `/dashboard/profile/` | — (admin can delete; not exposed publicly) |
| **Skill** | `/skills/add/` | Board, search, detail page, manage page | `/skills/<slug>/edit/` | `POST /skills/<slug>/delete/` with modal |
| **Booking** | `/skills/<slug>/book/` | Dashboards, header badge, skill detail state | accept / decline / complete / cancel | Closed requests remain as history (no destructive delete) |

**Validation layers**

1. **Browser hints** — HTML input types, `min`/`max`, maxlength and JavaScript counters, password meter and location hint. Forms deliberately carry `novalidate` so that server-side validation errors are always shown and demonstrated; JavaScript only assists.
2. **Django forms** — required fields, lengths, choices, email uniqueness, password confirmation and validators, teacher-aware duplicate-title detection, description ≥ 40 characters, availability ≥ 5 characters, duration 15–480 minutes, location required for in-person/hybrid (and cleared for online), message ≥ 15 characters, date bounds, duplicate requests, profile email uniqueness excluding the current account.
3. **Models and PostgreSQL** — field validators, `Skill.clean()`, `Booking.clean()`/`clean_fields()`, unique constraints, `PROTECT` and the partial unique index. The view also catches `IntegrityError` as a last line of defence and turns it into a form error.

**Examples of rejected input verified by tests:** blank registration; duplicate email in different case; mismatched/weak password; unchecked terms; in-person skill without a location; 10- or 500-minute session; duplicate title for the same teacher; second open request (caught by form *and* database); past date; date 200 days ahead; one-letter message; accepting an already accepted request; completing a pending request; cancelling someone else's request.

## 8. Testing and Results

### 8.1 Automated test suite

Command: `.\.venv\Scripts\python.exe manage.py test` — **102 tests, 102 passed** against PostgreSQL on 29 December 2026. The suite creates and destroys its own PostgreSQL test database (`test_skillbridge_3i4n`), so production/demo data is untouched. Tests use a fast password hasher only in the test environment; the application keeps Django's default PBKDF2 hasher.

| Test class | Tests | Focus |
|---|---:|---|
| `ModelTests` | 18 | User helpers, unique slugs and emails, title constraint, location/duration validation, category protection, cascades, booking teacher auto-fill, date range, self/inactive/duplicate rules and PostgreSQL constraint enforcement |
| `AuthTests` | 16 | Registration success and all main validation failures, email uniqueness, safe `next` handling, login with username and email (case-insensitive), wrong password, login-required redirects, POST-only logout |
| `SkillBrowseTests` | 16 | Live home/about stats, hiding paused skills and inactive teachers, pagination, search by title/teacher/category, category/level/mode/combined filters, sorting, AJAX partial-only response, related skills, paused visibility, custom 404 |
| `SkillCrudTests` | 16 | Login and ownership enforcement, create and role promotion, drafts, location/description/availability/duration validation, duplicate-title edge cases, editing (stable slug, clearing online location), deletion (405 on GET, 404 for non-owner, cascade) |
| `BookingFlowTests` | 26 | Request page and defaults, successful creation, every validation error, own/paused/duplicate blocks, rebooking after cancellation, every action transition, 403/404/405 cases, teacher and learner dashboards, upcoming sessions |
| `ProfileTests` | 5 | Profile update, duplicate email, short names, long bio, own email allowed, bio trimming |
| `AdminAndErrorTests` | 5 | Admin access control, all admin pages render, bulk publish/pause, custom 404, favicon redirect |

The scripted walkthrough finished with **42 of 42 checks passing**, with no unexpected console errors or 5xx responses.

Additional checks: `manage.py check` and `makemigrations --check --dry-run` are clean; `manage.py check --deploy` is clean with production settings; and a production-mode smoke test (`DEBUG=False`, HTTPS redirect, HSTS, WhiteNoise) passed 16/16 checks.

### 8.2 Browser walkthrough (real Chrome + local server + Render PostgreSQL)

The site was exercised end to end with a Playwright script driving headless Google Chrome:

* Register with an empty form shows 7 server-side validation errors; the strength meter scores a strong password 4/4; the show/hide button toggles the field.
* Successful registration logs in automatically, lands on the dashboard and shows a welcome toast.
* On the skill form, choosing *In person* marks the location field as required; a too-short description and missing location are rejected with 3 inline errors; the character counter tracks typing. A valid skill is published, appears on its detail page with the owner action card, is edited (title and 1-hour duration) and is later deleted with the confirmation modal, after which its URL returns 404.
* The booking form rejects an empty submit; a valid request appears as *Pending* in the learner's dashboard. The teacher sees it, accepts it through the confirmation modal, marks it completed, and the learner finds it as *Completed* in history. A second request is cancelled via the modal and moves to history as *Cancelled*.
* Logout from the user menu returns to the home page with a toast. Login as teacher and learner works.
* AJAX filtering: typing "python" returns 1 result and updates the URL without navigation; clearing the search returns all 12 published skills; the Creative Arts chip returns 2 skills; page 2 renders the remaining 3 cards.
* On a 390 px mobile viewport, the home page has zero horizontal overflow, the mobile menu opens, and Escape closes it.
* No uncaught JavaScript errors and no 5xx responses occurred.

### 8.3 Screenshots

The screenshots below were captured in Chrome at 1440 × 900 (desktop) and 390 × 844 (mobile) using the seeded demo data. Full-resolution files are in `screenshots/`. Full-page captures are tall; the report shows a framed top section of each page (and the whole frame for dialogs and mobile views). Open the PNG files in `screenshots/` to see each full page.

<div class="shot-grid">
<figure><img src="../screenshots/01-home.png" alt="SkillBridge home page"><figcaption><b>Figure 1.</b> Home page: hero, live stats, how it works, featured skills and categories.</figcaption></figure>
<figure><img src="../screenshots/02-skills.png" alt="Explore skills board"><figcaption><b>Figure 2.</b> Explore skills: search, category chips, filters, sorting and skill cards.</figcaption></figure>
<figure><img src="../screenshots/03-skill-detail.png" alt="Skill detail page"><figcaption><b>Figure 3.</b> Skill detail: session facts, description, teacher panel, request card and related skills.</figcaption></figure>
<figure><img src="../screenshots/12-booking-page.png" alt="Booking request page"><figcaption><b>Figure 4.</b> Request a lesson: date, time and goal form beside the skill summary.</figcaption></figure>
<figure><img src="../screenshots/05-register.png" alt="Register page"><figcaption><b>Figure 5.</b> Registration with role choices, community promise and certificate-style side panel.</figcaption></figure>
<figure><img src="../screenshots/06-login.png" alt="Login page"><figcaption><b>Figure 6.</b> Login with username or email and a collapsible demo-account hint for class demos.</figcaption></figure>
</div>

<div class="page-break"></div>

<div class="shot-grid">
<figure><img src="../screenshots/07-teacher-dashboard.png" alt="Teacher dashboard"><figcaption><b>Figure 7.</b> Teacher dashboard: pending requests to answer, accepted sessions and history.</figcaption></figure>
<figure><img src="../screenshots/11-learner-dashboard.png" alt="Learner dashboard"><figcaption><b>Figure 8.</b> Learner dashboard: stats, open requests with status and next steps.</figcaption></figure>
<figure><img src="../screenshots/08-manage-skills.png" alt="Manage skills page"><figcaption><b>Figure 9.</b> Manage skills: published/paused state, request counts, edit and delete actions.</figcaption></figure>
<figure><img src="../screenshots/09-add-skill.png" alt="Add skill form"><figcaption><b>Figure 10.</b> Share a skill: structured form with tips, character counter and publish switch.</figcaption></figure>
<figure><img src="../screenshots/14-skill-validation.png" alt="Skill form validation errors"><figcaption><b>Figure 11.</b> Server-side validation: short description and missing location for an in-person skill.</figcaption></figure>
<figure class="fit"><img src="../screenshots/17-accept-modal.png" alt="Confirmation modal"><figcaption><b>Figure 12.</b> Accessible confirmation modal before accepting a request.</figcaption></figure>
</div>

<div class="page-break"></div>

<div class="shot-grid shots-mobile">
<figure class="fit"><img src="../screenshots/10b-mobile-home-top.png" alt="Mobile home page"><figcaption><b>Figure 13.</b> Mobile home (390 px): stacked hero and swap-card art.</figcaption></figure>
<figure class="fit"><img src="../screenshots/10c-mobile-nav.png" alt="Mobile navigation menu"><figcaption><b>Figure 14.</b> Mobile navigation panel with links and account actions.</figcaption></figure>
<figure class="fit"><img src="../screenshots/13-register-validation.png" alt="Registration validation errors"><figcaption><b>Figure 15.</b> Empty registration submit: inline server-side errors on every required field.</figcaption></figure>
<figure class="fit wide"><img src="../screenshots/19-delete-modal.png" alt="Delete confirmation modal"><figcaption><b>Figure 16.</b> Delete confirmation naming the skill, with focus-safe cancel and confirm buttons.</figcaption></figure>
</div>

## 9. Security and Data Integrity

* **Passwords** are hashed with Django's default PBKDF2 hasher and checked by Django's password validators; plaintext passwords are never stored.
* **CSRF protection** is on for every POST form and POST-only action endpoint; logout and delete reject GET with 405.
* **Authorisation**: login-required views redirect to login with `?next=`; ownership checks return 404 for other members' skills; booking actions raise 403 for the wrong user; admin requires staff and superuser status as appropriate.
* **Injection and XSS**: the ORM parameterises queries; templates auto-escape user content. No raw SQL and no `|safe` on user data.
* **Race conditions**: the partial unique constraint prevents duplicate open requests even if two requests arrive together; the view catches `IntegrityError`. Booking status updates lock the row with `select_for_update()` inside `transaction.atomic()`.
* **Redirects**: `next` targets are validated with `url_has_allowed_host_and_scheme`.
* **Production configuration**: when `DEBUG=False`, secure cookies are on by default; `SECURE_PROXY_SSL_HEADER` trusts Render's forwarded HTTPS header; WhiteNoise serves static files; secrets live in environment variables only. `X_FRAME_OPTIONS=DENY`, `nosniff` and a same-origin referrer policy are set.
* **Demo data**: seed accounts use simple passwords for classroom demonstration and must be changed or removed before real use.

## 10. Challenges and Lessons Learned

* **Enforcing "one title per teacher" through a form.** Because the teacher is assigned in the view rather than chosen in the form, Django's automatic unique-constraint check skipped the rule during form validation. A test-style probe exposed this and the form now takes the teacher explicitly and checks title uniqueness (case-insensitively) before saving; the database constraint remains as a backstop.
* **AJAX results replacing themselves.** Replacing the `#skills-results` node meant a cached reference pointed at a detached element, so the loading state stopped appearing after the first filter. The script was corrected to look the node up on each request and to ignore stale finally blocks using a request token.
* **Keeping one board for people and scripts.** Rendering the same partial for full-page and AJAX requests avoided duplicated markup. Delegated event handling for pagination links survives results replacement, and a standard GET fallback keeps the board usable without JavaScript.
* **Remote PostgreSQL latency.** With the database hosted on Render, each page render performs several network round trips. Queries were trimmed with `select_related`, annotations and list materialisation, and tests use a fast hasher; correctness remained the priority.
* **Designing a recognisable identity.** Instead of a generic template, the interface uses a consistent "swap board" language — outlined cards, offset shadows, ticket stamps, bridge arcs and two locally hosted typefaces — with tokens shared across all modules.

## 11. Limitations and Future Work

* **No external deployment yet.** The site runs locally against Render PostgreSQL; `Procfile`, `build.sh` and `render.yaml` are provided for deployment but no public URL exists at the time of writing.
* **No email delivery.** Notifications are in-app only (dashboard lists, header badge, toasts); the email backend is the console backend.
* **No messaging or video.** Arrangements for where/how to meet are made outside the platform once a request is accepted.
* **No file uploads.** Avatars are generated from initials; skills have no images.
* **Single time zone.** All dates and times are displayed in the server's configured time zone.
* **Future work:** email reminders, password-reset emails via an SMTP provider, in-app messaging, calendar export, ratings after completed sessions, saved skills, richer admin analytics and a deploy button for Render.

## 12. Conclusion

SkillBridge meets the brief: it is a working, database-backed web application built with HTML, CSS, JavaScript, Python, Django and PostgreSQL. Members can register and log in, publish and manage skills, search and filter the board interactively, request lessons, and follow those requests through a guarded status workflow across personal dashboards. CRUD operations, ownership rules and multi-layer validation are demonstrated in the interface and verified by 102 automated tests plus a real-browser walkthrough. The deliverable includes the source code, proposal, this report, screenshots and deployment-ready configuration.

## 13. Group Contributions

Group member names were not supplied while preparing this report; complete the table before submission.

| Member | Name / Registration | Contributions (edit as appropriate) |
|---|---|---|
| 1 | `[Full name] — [Reg. no.]` | Proposal, database models, forms and validation, authentication |
| 2 | `[Full name] — [Reg. no.]` | Views, CRUD, booking workflow, dashboards, admin |
| 3 | `[Full name] — [Reg. no.]` | Visual design system, templates, JavaScript interactivity, responsiveness |
| 4 | `[Full name] — [Reg. no.]` | Automated tests, Chrome walkthrough, screenshots, report, demo |

## References

* Django Software Foundation. *Django 6.0 documentation* — models, forms, authentication, testing, admin. https://docs.djangoproject.com/en/6.0/
* PostgreSQL Global Development Group. *PostgreSQL 18 documentation* — constraints and indexes. https://www.postgresql.org/docs/18/
* MDN Web Docs. *Fetch API, FormData, AbortController, DOMParser, History API*. https://developer.mozilla.org/
* Playwright. *Python documentation*. https://playwright.dev/python/
* WhiteNoise. *WhiteNoise documentation*. https://whitenoise.readthedocs.io/

## Appendix A — Demo Accounts and Run Commands

**Demo accounts** (password `SkillBridge2026!` unless noted): `amina` (learner), `maya`, `tunde`, `sofia`, `daniel`, `leila`, `noah` (teachers/members), `brian` (member); admin `admin` / `SkillBridgeAdmin2026!`.

```powershell
# from D:\temb\ahmed
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
# open http://127.0.0.1:8000/

.\.venv\Scripts\python.exe manage.py test      # 102 tests against PostgreSQL
.\.venv\Scripts\python.exe manage.py check
```
