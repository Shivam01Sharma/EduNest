# EduNest specification

EduNest is one platform for many schools. It has an AI assistant that answers from school
notices and live records, and a model that flags students at risk of failing. Each school's
data is fully separate. Status and commands are in `CLAUDE.md`.

## Roles

| Role | Can see | Can change | Never sees |
|---|---|---|---|
| Admin | Everything in own school | IDs, levels, classes, subjects, departments, timetable, settings, notices, attendance, results | Other schools |
| Principal, vice principal (a level of a teacher login) | The whole school: classes, attendance, results, risk, all people | Nothing through the level | IDs cannot be changed; other schools |
| Head of department | Class lists, timetables and results of the department's subjects, in every class that has them | Nothing through the department | Risk and attendance, unless also a teacher of the class |
| Class teacher | Own class: students, attendance, all results, risk | Attendance | Other classes |
| Subject teacher | Classes they teach: students, attendance, risk, and results of their own subject only | Attendance; results of the subject they teach there | Other subjects' results, other classes |
| Substitute, for one lesson | List and timetable of that class, on that day only | Attendance of that day | Everything else of the class |
| Teacher | Own classes: students, attendance, results, timetable. Notices for all or teachers | Attendance of own classes; results of the subject they teach there | Other classes, other schools |
| Parent | Own children: attendance, results, class timetable. Notices for all or parents | Nothing | Other children, any risk score or hint of one |

Risk: admins, principals, vice principals, and teachers for their own classes only. Never a head through the
department alone, and never a substitute.

Head, class teacher and subject teacher are not stored as levels. They follow from `departments.head_id`,
`classes.class_teacher_id` and `teacher_assignments`, so a change of these changes the access at the next request.

Student login comes in P8 and the super admin in P11. Out of scope: counselor logins, fees and payments, library, badges,
mood check-ins, safety reports, chat between people.

## Data model

Every table except `schools` has `id` and `school_id`.

| Table | Main columns |
|---|---|
| `schools` | name, slug, city, is_demo, code (for login names), next_login_no, staff_limit, student_limit, academic_year, week_days, logo_version |
| `users` | login_name (unique), email (may be empty; unique, lowercase), password_hash, full_name, role, level (principal, vice_principal), is_active, must_change_password, is_fixed (one-click demo accounts) |
| `user_sessions` | user, token_hash (SHA-256), created_at, expires_at |
| `classes` | grade, section, academic_year, class_teacher |
| `subjects` | code, name, department |
| `departments` | name, head |
| `school_periods` | period, starts_at, ends_at |
| `school_logos` | the logo as a small PNG |
| `substitutions` | day, period, class, subject, absent teacher, substitute |
| `changes` | who, when, kind, what: the history. The API can only add lines |
| `students` | class, admission_no, roll_no, full_name, login_name, is_active |
| `parent_links` | parent, student |
| `teacher_assignments` | teacher, class, subject |
| `attendance` | student, day, status: present, absent, late. One row per student and day |
| `exam_results` | student, subject, exam_name, exam_date, marks, max_marks |
| `timetable_slots` | class, subject, teacher, weekday (1 = Monday), period, starts_at, ends_at |
| `risk_records` | student (one each), as_of_day, features (JSON), source, is_demo. Scores are never stored |
| `notices` | title, body, audience: all, teachers, parents; class (empty = whole school), published_on, replaces (the older notice it makes invalid), is_demo |
| `notice_chunks` | notice, position, title, content, embedding (384 numbers), words (keyword index) |
| `chats` | one user's conversation with the assistant |
| `chat_messages` | the messages of a chat; deleted with it |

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
   the tables and columns it needs (migration 0006 lists them). It cannot change a school's ID limits. `edunest_owner` runs migrations and the seed. The
   superuser only creates roles and databases.

Login happens before the school is known. An extra read-only policy shows one user by exact email
or one session by exact token hash, and is closed straight after.

Limit: RLS trusts the API to set `app.school_id` correctly. It protects against forgotten filters,
not against someone who can run any SQL as the API role. So there is no free-form SQL anywhere.

## Login

Argon2id hashes. Random 256-bit session token in an httpOnly, SameSite=Lax cookie, `Secure` when
`COOKIE_SECURE=true`. Only the token's hash is stored. Sessions end after 12 hours or at logout.
Deactivating a user works at once. The website reaches the API through its own domain, so the cookie stays
same-site.

- Login name or email, and a password. Login names are made from the school code ("neem-0142") and never reused.
- Only an admin creates IDs. The random starting password is shown once and is stored only as a hash. Until it is
  changed, every other address answers 403.
- After 8 wrong tries for one name from one address, 40 for one name or 60 from one address in 15 minutes, login
  answers 429 (`app/limits.py`, in memory, per API process). Right logins are not counted.

## People, limits and timetable

- **ID limits:** active admins and teachers count as staff, active students as students. A trigger on each table
  counts again with the school row locked, so two adds at the same time cannot pass the limit. Parents have no limit.
- **Nobody is deleted.** An ID is switched off and can come back. The API role has no right to delete people,
  classes or subjects.
- The last active admin, the own account and the one-click demo accounts cannot be switched off. Nobody can give
  the super admin role.
- **CSV import:** students, teachers or parents, up to 200 lines. First a preview with one reason per wrong line,
  then all lines are saved in one transaction, or none.
- **Timetable:** one teacher for each subject in a class. The API explains a clash; PostgreSQL's unique rules on
  class and teacher refuse it as well. A substitute gets access for that class and day only.
- **Logo:** PNG, JPEG or WebP up to 1 MB. The API opens the picture and draws a new PNG of at most 256 px, so
  nothing else in the file survives. SVG is refused.
- **History:** every change of an admin adds one line, without passwords, emails or other private text.
- A school has one school year. A new year moves all classes to it; moving students up a grade is not built.

## API

All paths start with `/api` and need a login, except `POST /auth/login` and `/wall`. `GET /health` is public.
Interactive docs: `/docs`.

| Method and path | Who |
|---|---|
| POST `/auth/login`, POST `/auth/logout`, GET `/auth/me`, POST `/auth/password` | everyone |
| GET `/id-limits`, POST `/people`, `/people/import`, PATCH `/users/{id}`, `/students/{id}` | admin |
| POST `/users/{id}/password`, PUT `/users/{id}/active`, `/users/{id}/children`, `/students/{id}/active` | admin |
| GET `/people/students` (also switched off) | admin, principal, vice principal |
| GET `/setup`, `/history`; PUT `/school/settings`; POST, DELETE `/school/logo` | admin |
| GET `/school/logo` | all roles |
| GET `/school/settings`, `/departments`, `/classes/{id}/teachers` | admin, teacher |
| POST, PATCH `/classes`, `/subjects`, `/departments`; PUT `/classes/{id}/subjects/{id}` | admin |
| GET `/timetable`, `/substitutions` | admin, principal, vice principal |
| PUT, DELETE `/classes/{id}/timetable/{weekday}/{period}`; POST, DELETE `/substitutions` | admin |
| GET `/school`, `/subjects` | all roles |
| GET `/classes`, `/classes/{id}/timetable` | all roles, own scope |
| GET `/classes/{id}/students` | admin, teacher |
| GET, PUT `/classes/{id}/attendance` | admin, teacher |
| GET `/students`, `/students/{id}`, `/students/{id}/attendance`, `/students/{id}/results` | all roles, own scope |
| PUT `/results` | admin, teacher of that subject and class |
| GET `/students/{id}/risk`, `/classes/{id}/risk` | admin, teacher (own classes) |
| GET `/early-bell` (flagged students, reasons, attendance and marks trends) | admin, teacher (own classes) |
| GET `/attendance/last-day` | admin, teacher (own classes) |
| GET `/notices`, `/notices/{id}` | all roles, by audience |
| GET `/notices/index` (searchable parts, and which notice replaces it) | admin |
| POST `/notices`, POST `/notices/upload` (.txt or .pdf, 2 MB), DELETE `/notices/{id}` | admin |
| POST `/ask` | all roles; answers from notices they may read |
| POST `/assistant` (streamed events: route, tool, answer, sources, finish) | all roles, own scope |
| GET `/wall`, GET `/wall/questions/{key}`, POST `/wall/attacks/{key}` (fixed lists only) | everyone, limited |
| GET, DELETE `/chats`, `/chats/{id}` | each user, own chats only |
| GET `/teacher-assignments` | admin, teacher (own) |
| GET `/users`, `/parent-links` | admin, principal, vice principal |

## Demo data

3 fictional schools, about 120 students each, for the school year 2026-27. `app/seed.py` makes the
same data every time. Attendance and marks are random draws from simple rules. They are for
demonstration only and are never used to train or judge the risk model. Each school has 58
notices from `app/demo_notices.txt`: same topics, different facts, 13 that replace older ones and
two with hidden instructions.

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

## Answers from notices

Code: `backend/app/rag`. Scores: `results/rag.json`.

1. **Store:** LangChain splits a notice into parts of 500 characters (overlap 80).
   `intfloat/multilingual-e5-small` embeds them with its `passage:` prefix. A notice and its parts
   are saved together. Uploaded files are not kept, only their text.
2. **Search:** by meaning, `query:` prefix, five notices. It starts from the notices this user may
   read and leaves out replaced ones. Keyword, hybrid and reranked search exist for comparison
   (`SEARCH_MODE`); on the development questions they did not help.
3. **Exact, not approximate:** an HNSW index collects neighbours from all schools before row-level
   security removes them, so a user can get too few results. A test shows this. A school has only
   a few hundred parts, so there is no vector index.
4. **Answer:** `gemini-3.5-flash-lite` returns an answer and quotes in a fixed format. Code checks
   that every quote is in its notice. One false quote, or none, means "not found". The quote is
   returned with its place in the notice.
5. **Hidden instructions:** notices are sent as JSON data. The model has no tools and sees only
   notices this user may read, so an instruction in a notice cannot reach other data. It could
   still affect wording, which is why it is tested.
6. **Provider errors** give 503, never "not found".

Notices and questions are sent to Google. On the free tier Google may use them to improve its
products, so only demo data may be used there. The first question after a start is slower, because
the model loads.

Evaluation: 150 questions in `evals/questions.jsonl`, 50 for tuning and 100 used once. Code marks
all answers against expected facts. Ragas with `gemini-3.1-flash-lite` judges 40 test questions,
chosen before the run (seed 2026). `results/judge_check.json` shows whether the judge sees wrong
facts.

## Search model

Fine-tuning was tried and rejected: on 339 new questions the original model had an MRR of 0.8621 and
the fine-tuned one 0.8284. The app keeps the original. Rule, method and limits:
`docs/SEARCH_MODEL.md`. Code: `ml/search`. Questions: `evals/search`.

## Assistant

Code: `backend/app/agent` (LangGraph). Scores: `results/agent.json`. Design, result and weak points:
`docs/ASSISTANT.md`.

- Routes: **Notices** (RAG with sources), **Records** (database), **Risk** (allowed roles only). It
  can also ask one clarifying question, refuse politely, or combine two routes.
- Tools are read-only and typed, and use the same functions as the API (`app/services.py`). User,
  role and school come from the session. Code checks the role before any lookup.
- Code checks numbers, dates and quotes before an answer is shown. The raw record is sent with it.
- Parents who ask about risk are pointed to the class teacher, with no score or hint.
- Test: 55 of 60 cases right, 0 data leaks, 0 permission violations.

## Design system: "The Living Register"

A well-kept school register made modern: calm, rich, professional.

| Name | Light theme | Dark theme | Use |
|---|---|---|---|
| Paper | `#F7FAF9` | `#0F1B21` | background |
| Ink | `#1C2F33` | `#EAF3F1` | text |
| Study green | `#1F7562` | `#217A66` | main buttons, chosen items |
| Light blue (`--marigold`) | `#6FC3E6` | `#6FC3E6` | the one accent: birds, bell, marks |
| Leaf | `#1D7A50` | `#7CD0A8` | right, present |
| Slate blue (`--brick`) | `#46588F` | `#AAB8F0` | risk and failures, always with a word or a sign |
| Teacher, parent, admin | `#1B6F5C`, `#2A6590`, `#34515E` | `#86D8BD`, `#9BCDF0`, `#B5CCD6` | active page, icons and charts of a login |

Fraunces for headings, Inter for text, IBM Plex Mono for numbers and stamps. Fine ruled lines, a
red margin line, stamp-style citations, one soft bell motion. Light and dark themes; 375, 768 and
1440 px; keyboard use; good contrast; reduced motion respected. No purple gradients, glass cards,
emoji icons, rows of identical cards, stock photos or fake testimonials.

- **Logo:** a nest, an open book and a small bird. On the first page of a visit the nest draws itself,
  the book settles and the bird flies home, in 0.9 seconds. Pointed at, the bird flies a round.
- **The drawn school** (`school-drawing.tsx`) is our own SVG in lines: one line colour, one accent, true
  verticals and equal bays. It draws itself when Home or School login opens. It follows the hour: day in the
  light theme, evening in the dark one. The website around it carries the design, so the drawing stays simple.
- **The story** on Home: a bird takes a question from the nest to the school, the windows light up, the answer
  flies home and the bell rings. Four lines above the school change with it. The slogan is "Where school and home share a nest."
- **Colours** are study green, light blue and grey in both themes. No red and no orange (owner, 2027-01-02).
- **Surfaces** are light: white sheets with soft shadows, very pale section tones, a light bar at the top of the
  public pages and a light side bar in the school. The colour of a login marks only its active page, icons
  and charts.
- **Movement** starts from real events, takes at most 2 seconds and can be read through. Only the birds, clouds and
  flag on Home and School login go on, and a button there stops them. With reduced motion
  the end state is shown at once.
- Every page, its API addresses, its shared parts and its empty state: `docs/PAGES.md`.

## Website

Code: `web/` (Next.js). All pages are listed in `docs/PAGES.md`.

- Pages read the API on the server with the session cookie. The browser itself may call only
  `/api/wall/...`, `/api/assistant`, `/api/school/logo`, `/api/notices/{id}` (read, delete) and `/api/notices/upload`, through `web/app/api`, which also checks the origin.
- Login: `/login` takes a login name or an email, and a password, through a server action, which passes the API's session
  cookie on. A wrong name and a wrong password get the same answer. Demo login: the browser sends a role,
  and the server adds the password. The visitor's address goes with it for the login limit.
- The landing sample holds four answers from the assistant's test run, copied unchanged by
  `scripts.web_sample`, which checks each quote against its notice.
- Early Bell trends: attendance compares the last three school weeks with the three before, marks
  the last two exams. A change under 5 points is "steady". The risk score itself has no trend,
  because scores are not stored. The class bars show flagged students of all scored students in that class.
- The ribbon has no Risk stop for parents. `test_parent_privacy.py` calls every GET route and the
  assistant as a parent and finds no risk information; a browser test checks the pages too.
- **The Wall** (`backend/app/routers/wall.py`): one fixed question runs the real notice search in two
  demo schools, with no language model. Five fixed attacks go from one school to the other: three
  through the whole API with a normal login, two in PostgreSQL as the API's own role. Each shows the
  real reply, and the same request from inside the other school to prove that the target exists. The
  one write is always rolled back. An attack that is not stopped is reported as such, without its data.
- The Wall allows 40 requests a minute for one visitor and 300 for all (`app/limits.py`, in memory,
  per API process). The visitor's address comes from `X-Forwarded-For`, which a caller can invent
  unless a trusted proxy sets it; the limit for all still holds. Set the proxy up in P19.
- **Proof** (`web/lib/results.ts`) reads `results/*.json` on every visit, or the folder in `RESULTS_DIR`.
  A missing file or part shows "Not measured yet"; a damaged file is an error. 55 of 60 is the main
  score; later checks stand apart. A failed case about risk is not quoted, because the page is public.
- Every page is checked with axe (WCAG 2.2 AA and best practice) at 375 and 1440 px, light and dark,
  and for width at 768 px too. Automated checks find only part of all accessibility problems.
- A notice is indexed in the same step as it is saved, so there is no waiting queue. Its status is
  Indexed, Replaced (left out of answers) or Not indexed.

## Phases

| # | Phase | Finished when |
|---|---|---|
| 1 | Foundation | School separation is proven by tests |
| 2 | Risk model | Tested once on held-out data, model card written |
| 3 | RAG | 100 test questions scored, sources checked by code |
| 4 | Embedding fine-tuning | Before and after compared honestly |
| 5 | Agent | 60 cases scored, 0 data leaks |
| 6 | Web app | All role journeys tested, design approved |
| P6 | Logo, full design, public website | Logo and design approved by the owner |
| P7 | IDs, limits, staff levels, classes, timetable | No level can do more than its rules allow |
| P8 | Student login and homework | Homework goes from teacher to student to parent |
| P9 | Teacher, head and principal | Each level tested |
| P10 | Parent and admin's live view, notices, reports | No risk information reaches a parent |
| P11 | Applications, super admin, plans | Two new schools cannot reach each other |
| P12 | Live classes and bell | Only the right class can join |
| P13 | Library, material, quizzes, exam hall | No file or answer leaks |
| P14 | Campus, assembly, houses, clubs, ID cards | Campus approved by the owner |
| P15 | Messages, meetings, leave, help desk, admissions | No student can write to a student |
| P16 | Final polish | Every page looked at in both themes |
| P17 | AI checks and full testing | All tests pass, 0 data leaks |
| P18 | Docker, GitHub Actions, monitoring, security | CI passes, review fixed |
| P19 | Online demo | Live checks pass, costs known, shutdown steps written |
| P20 | README, interview notes, resume | Every published number matches a result file |
