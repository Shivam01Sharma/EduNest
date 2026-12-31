# EduNest specification

EduNest is one platform for many schools. It has an AI assistant that answers from school
notices and live records, and a model that flags students at risk of failing. Each school's
data is fully separate. Status and commands are in `CLAUDE.md`.

## Roles

| Role | Can see | Can change | Never sees |
|---|---|---|---|
| Admin | Everything in own school | Notices, attendance, results | Other schools |
| Teacher | Own classes: students, attendance, results, timetable. Notices for all or teachers | Attendance of own classes; results of the subject they teach there | Other classes, other schools |
| Parent | Own children: attendance, results, class timetable. Notices for all or parents | Nothing | Other children, any risk score or hint of one |

Risk (Phase 2 onward): admins, and teachers for their own classes only.

Out of scope: super admin, student and counselor logins, fees and payments, library, badges,
mood check-ins, safety reports, chat between people.

## Data model

Every table except `schools` has `id` and `school_id`.

| Table | Main columns |
|---|---|
| `schools` | name, slug, city, is_demo |
| `users` | email (unique, lowercase), password_hash, full_name, role, is_active |
| `user_sessions` | user, token_hash (SHA-256), created_at, expires_at |
| `classes` | grade, section, academic_year |
| `subjects` | code, name |
| `students` | class, admission_no, roll_no, full_name |
| `parent_links` | parent, student |
| `teacher_assignments` | teacher, class, subject |
| `attendance` | student, day, status: present, absent, late. One row per student and day |
| `exam_results` | student, subject, exam_name, exam_date, marks, max_marks |
| `timetable_slots` | class, subject, teacher, weekday (1 = Monday), period, starts_at, ends_at |
| `risk_records` | student (one each), as_of_day, features (JSON), source, is_demo. Scores are never stored |
| `notices` | title, body, audience: all, teachers, parents; class (empty = whole school), published_on, is_demo |

## School separation

1. **Session:** user, role and school come only from the session cookie. Request bodies with
   unknown fields such as `school_id` are rejected.
2. **Code:** `app/scope.py` holds the school and role limits used by every endpoint. A record that
   does not exist and one that is not yours both give 404.
3. **Row-level security:** each table has a policy comparing `school_id` with the setting
   `app.school_id`. It lasts one transaction. If it is missing, no rows match. `FORCE` applies the
   policy to the table owner too.
4. **Foreign keys** use `(school_id, id)`, so a row cannot point at another school's row.
5. **Database roles:** `edunest_app` (API) owns nothing, cannot bypass RLS and can write only
   sessions, attendance, results and notices. `edunest_owner` runs migrations and the seed. The
   superuser only creates roles and databases.

Login happens before the school is known. An extra read-only policy shows one user by exact email
or one session by exact token hash, and is closed straight after.

Limit: RLS trusts the API to set `app.school_id` correctly. It protects against forgotten filters,
not against someone who can run any SQL as the API role. So there is no free-form SQL anywhere.

## Login

Argon2id hashes. Random 256-bit session token in an httpOnly, SameSite=Lax cookie, `Secure` when
`COOKIE_SECURE=true`. Only the token's hash is stored. Sessions end after 12 hours or at logout.
Deactivating a user works at once. Login rate limiting is part of Phase 7. In Phase 6 the website
must reach the API through its own domain so that the cookie stays same-site.

## API

All paths start with `/api` and need a login, except `POST /auth/login`. `GET /health` is public.
Interactive docs: `/docs`.

| Method and path | Who |
|---|---|
| POST `/auth/login`, POST `/auth/logout`, GET `/auth/me` | everyone |
| GET `/school`, `/subjects` | all roles |
| GET `/classes`, `/classes/{id}/timetable` | all roles, own scope |
| GET `/classes/{id}/students` | admin, teacher |
| GET, PUT `/classes/{id}/attendance` | admin, teacher |
| GET `/students`, `/students/{id}`, `/students/{id}/attendance`, `/students/{id}/results` | all roles, own scope |
| PUT `/results` | admin, teacher of that subject and class |
| GET `/students/{id}/risk`, `/classes/{id}/risk` | admin, teacher (own classes) |
| GET `/notices`, `/notices/{id}` | all roles, by audience |
| POST `/notices`, DELETE `/notices/{id}` | admin |
| GET `/teacher-assignments` | admin, teacher (own) |
| GET `/users`, `/parent-links` | admin |

## Demo data

3 fictional schools, about 120 students each, for the school year 2026-27. `app/seed.py` makes the
same data every time. Attendance and marks are random draws from simple rules. They are for
demonstration only and are never used to train or judge the risk model. Phase 3 brings the
notices to about 60 per school.

## Risk model

Details, results and limits: `docs/MODEL_CARD.md`. Data: `docs/DATA.md`.

- XGBoost on OULAD features known by day 60. Target: Fail or Withdrawn. Test set: 2014J, used once
  per model version; `risk.evaluate` refuses a second run.
- `ml/` has its own environment. The API needs only `ml/artifacts/<version>/`, chosen with
  `RISK_MODEL`, and works out scores when asked.
- Reasons are SHAP values turned into fixed sentences in `backend/app/risk.py`: at most three,
  strongest first, stating facts and never causes.
- Every answer carries the model version, the demo label and a caution. Parents get 403 before any
  lookup, so the answer is the same for every student.
- Demo students have invented OULAD-style records made by `ml/risk/demo_records.py`.

## Assistant and models (later phases)

- Routes: **Notices** (RAG with sources), **Records** (database), **Risk** (allowed roles only). It
  can also ask one clarifying question, refuse politely, or combine two routes. LangGraph,
  read-only tools.
- RAG: LangChain, `intfloat/multilingual-e5-small`, pgvector, meaning and keyword search,
  reranking, Gemini API. No source means no answer. English and Hinglish.

## Design system: "The Living Register"

A well-kept school register made modern: calm, rich, professional.

| Token | Colour | Use |
|---|---|---|
| Ink navy | `#14213D` | text, main areas |
| Paper | `#FAF8F3` | background |
| Marigold | `#E9A23B` | attention |
| Leaf | `#2F7D5B` | good |
| Brick | `#B5452F` | risk |

Fraunces for headings, Inter for text, IBM Plex Mono for numbers and stamps. Fine ruled lines, a
red margin line, stamp-style citations, one soft bell motion. Light and dark themes; 375, 768 and
1440 px; keyboard use; good contrast; reduced motion respected. No purple gradients, glass cards,
emoji icons, rows of identical cards, stock photos or fake testimonials.

Pages: Landing, Ask, Early Bell (teacher), Admin, Parent, The Wall, Proof.

## Phases

| # | Phase | Finished when |
|---|---|---|
| 1 | Foundation | School separation is proven by tests |
| 2 | Risk model | Tested once on held-out data, model card written |
| 3 | RAG | 100 test questions scored, sources checked by code |
| 4 | Embedding fine-tuning | Before and after compared honestly |
| 5 | Agent | 60 cases scored, 0 data leaks |
| 6 | Web app | All role journeys tested, design approved |
| 7 | MLOps and security | Clean start with one command, CI ready, review fixed |
| 8 | Deployment | Live checks pass, costs known, shutdown steps written |
| 9 | Final proof | Every published number matches a result file |
