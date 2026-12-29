# SkillBridge — Project Proposal

**A web-based skill-sharing and knowledge-exchange platform**

| | |
|---|---|
| **Course / unit** | `[Course code and title]` |
| **Lecturer** | `[Lecturer name]` |
| **Group members** | `[Member 1 — Full name, Registration number]`<br>`[Member 2 — Full name, Registration number]`<br>`[Member 3 — Full name, Registration number]`<br>`[Member 4 — Full name, Registration number]` |
| **Date** | December 2026 |
| **Proposed stack** | HTML, CSS, JavaScript, Python, Django, PostgreSQL |

> **Note before submission:** group member names and registration numbers were not supplied when this document was prepared, so they appear as placeholders above. Replace them before submitting. This proposal documents the plan for SkillBridge; it does not claim that the proposal was approved by the lecturer before development.

---

## 1. Proposed Title

**SkillBridge: A Web-Based Skill-Sharing and Knowledge-Exchange Platform**

## 2. Problem Statement

People around us already hold practical skills — a colleague who can make spreadsheets do the boring work, a neighbour who repairs bicycles, a classmate who paints, a friend who has mastered conversational Spanish. At the same time, other people want to learn exactly those skills but have no easy, trustworthy way to find someone willing to teach them.

Existing options each leave a gap:

* **Formal classes are expensive and slow.** They follow a fixed syllabus and a fixed calendar, which does not suit someone who only needs one focused hour on one specific task.
* **Video platforms are passive.** A learner can watch endless tutorials but cannot ask a question, agree on a time, or get guidance matched to their goal.
* **Social media and chat groups are noisy and unstructured.** Requests get buried, there is no record of who agreed to teach whom, and there is no simple way to track whether a session actually happened.
* **Notice boards and word of mouth do not scale.** They depend on who happens to see a poster, and there is no search, filtering or status tracking.

What is missing is a **lightweight, structured middle ground**: a place where someone can list a skill in a few minutes, a learner can search and send a clear request with a suggested date and goal, and both sides can see the request through from *pending* to *accepted* to *completed*.

## 3. Purpose of the Project

The purpose of **SkillBridge** is to build a working web platform that makes peer-to-peer skill exchange easy to discover, easy to request and easy to manage. The platform treats every member as both a potential teacher and a potential learner: sharing a skill should feel as simple as posting a notice, and requesting a lesson should feel as clear as booking a ticket.

The project also serves an academic purpose: to design and implement a complete, database-driven web application that demonstrates the full stack of skills covered in the course — semantic HTML, responsive CSS, client-side JavaScript, server-rendered Django views, form validation, relational database design, authentication, access control and automated testing.

## 4. Target Users

| User group | Who they are | What they need from SkillBridge |
|---|---|---|
| **Student teachers** | Students who know a practical skill (coding, design, a language, study techniques, music) | A simple way to publish a skill and respond to requests between classes |
| **Student learners** | Students who want a specific skill without paying for a full course | Search and filters, honest skill descriptions, and a clear way to request a session |
| **Community members / young professionals** | People outside campus (hobbyists, artisans, early-career workers) | A low-friction channel to share skills such as cooking, repairs, budgeting, public speaking or interview practice |
| **Administrators / lecturers** | Staff overseeing the platform | A secure admin area to manage members, categories, skills and requests, and to pause inappropriate content |

## 5. Proposed Features (at least five)

1. **User registration and login.** Members create an account with their name, username, unique email, a role preference (*learn*, *teach*, or *both*) and a password. The server validates every field (required fields, email format and uniqueness, password strength, password confirmation, community promise). Members can log in with either username or email and log out securely.
2. **Browse, search and filter skills.** A public board lists published skills nine at a time. Visitors can search across titles, descriptions, teachers and categories, filter by category, level and session format (online, in person, hybrid), sort results, and page through results. Search, filters and pagination update live without reloading the whole page, while still working without JavaScript.
3. **Add and manage skills (CRUD).** Logged-in members publish a skill with a title, category, description, level, format, duration, availability, meeting place where needed and a publish toggle. Owners can edit or delete their own skills from a dedicated *Manage skills* page; nobody else can. The server rejects incomplete or invalid skills with clear, inline messages.
4. **Request learning sessions.** A logged-in learner opens a skill and sends a request with a preferred date, time and a short message about their goal. Validation prevents past dates, dates too far ahead, messages that are too short, requests for one's own skill, requests for paused skills and duplicate open requests for the same skill.
5. **Dashboard with request workflow.** A personal dashboard shows pending requests waiting for the teacher's answer, accepted sessions, upcoming meetings, requests the member has sent as a learner, and history (completed, declined and cancelled). Teachers can **accept**, **decline** or **mark completed**; learners can **cancel**. Each action is checked on the server so only the right person can perform it at the right stage.
6. **Skill detail pages and teacher profiles.** Each skill has its own page with description, session facts, teacher information, related skills in the same category, and a call-to-action tailored to who is viewing it (request, view your request, or edit your own skill).
7. **Profile management.** Members update their name, email, role, location and short bio.
8. **Admin and content moderation.** A staff-only Django admin lets administrators manage users, categories, skills and requests, and quickly publish or pause skills.

## 6. Database Plan (PostgreSQL)

The system will use a relational PostgreSQL database with four related models:

* **User** (custom Django user): account details plus role, location and bio. One user can teach many skills and make many learning requests.
* **Category**: groups skills (for example Creative Arts, Technology & Code, Language & Communication). One category contains many skills.
* **Skill**: belongs to one teacher and one category; records format, level, duration, availability, location and published state.
* **Booking**: a learning request from one learner to the teacher of one skill, with date, time, message and status (pending, accepted, declined, completed, cancelled).

Key integrity rules will be enforced in the database as well as in forms: unique email addresses, unique skill titles per teacher, category protection when skills exist, and at most one open request per learner per skill (a partial unique constraint covering *pending* and *accepted* requests).

## 7. Proposed Technology Stack

| Layer | Tools |
|---|---|
| Structure | HTML5, Django templates |
| Presentation | CSS3 (custom responsive design system, no page builder) |
| Behaviour | JavaScript (fetch-based live filtering, modal confirmation, password tools, counters, mobile navigation) |
| Server | Python, Django |
| Database | PostgreSQL |
| Version control | Git |
| Browser for testing | Google Chrome |

The site will **not** use SQLite or MongoDB. All data will live in PostgreSQL, including during development and testing.

## 8. Minimum Pages / Screens

Home, About, Register, Login, Explore Skills (board), Skill Detail, Add Skill, Edit Skill, Manage Skills, Dashboard, Booking (request) page, Profile, plus branded error pages (403, 404, 500) and the Django admin.

## 9. Success Criteria

* A new visitor can register, publish a skill, find another skill, request a session and see the request on their dashboard.
* A teacher can accept, decline and complete requests, and a learner can cancel their own request; unauthorised users cannot.
* All forms reject invalid data on the server with helpful messages, and database constraints back up the application rules.
* CRUD operations work end to end: create, read, update and delete.
* The interface is usable on a phone-width screen and with a keyboard.
* Automated tests pass against PostgreSQL, and the main flows are demonstrated live in Chrome during the group demo.

## 10. Plan of Work

| Week | Activity |
|---|---|
| 1 | Proposal, requirements, database and page design |
| 2 | Django project, models, migrations, authentication, forms |
| 3 | Skill CRUD, browse/search/filter, booking workflow, dashboards |
| 4 | Responsive design and JavaScript enhancements, admin, seed data |
| 5 | Testing (automated + Chrome), bug fixes, screenshots, report, demo preparation |

## 11. Expected Deliverables

A working website on a local machine (and deployment-ready configuration), complete source code, this PDF proposal, a short PDF report, screenshots in `screenshots/`, automated tests, and a live group demonstration.
