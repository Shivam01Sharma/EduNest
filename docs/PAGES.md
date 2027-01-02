# Pages of the website

Read this before you change or add a page. Code: `web/app` (pages) and `web/components` (shared parts).
API addresses are written without `/api`. "Server" means that the page reads them on the server with the
session cookie. "Browser" means that the browser calls them through `web/app/api`.

## Public pages

| Page | Address | Main point | API | Own parts | If there is nothing |
|---|---|---|---|---|---|
| Home | `/` | The drawn school at the start of a day, one sentence, two buttons | None. Saved answers from `web/content/samples.json` | `school-drawing`, `sample`, `three-routes`, `school-day`, `demo-doors` | Not possible: the content is fixed |
| Features | `/features` (`#teacher`, `#parent`, `#admin`) | One part for each login that works, in its colour, with a real piece of the product | None. The same saved answers | `route-ribbon`, `source-stamp`, `record-card`, `side-panel` | Not possible: the content is fixed |
| School login | `/login` (`?ended=1` after a session has ended) | The school gate beside a simple form | Server action: POST `/auth/login` | `login-form`, `form` (Field), `demo-doors`, `school-drawing` | Errors: under the field, or above the form if the login is refused or the API is silent |
| Your password | `/new-password` | Choose an own password; the first stop of a new ID | Server: `/auth/me`. Action: POST `/auth/password` | `password-form` | A demo account is told that its password stays |
| The Wall | `/wall` | Two schools, a wall, and the server's real replies | Server: GET `/wall`, `/wall/questions/{key}`. Browser: the same questions, POST `/wall/attacks/{key}` | `wall-question`, `wall-attacks`, `wall-scene` | "The demo schools are not answering" |
| Proof | `/proof` | Four large numbers, then every result and failure | None. Reads `results/*.json` or `RESULTS_DIR` | `proof` (FrontPage, CaseRegister, Failures, Figures, Receipt, Limits) | "Not measured yet" for each missing file, and no first page |

## School pages

All need a login. Without one they go to `/login?ended=1`, and with a starting password to `/new-password`. For a login that may not open the page,
it is "There is no such page", and the API refuses as well.

| Page | Address | Who | Main point | API | Own parts | If there is nothing |
|---|---|---|---|---|---|---|
| Overview | `/overview` | Admin | How many students came on the last marked day | Server: `/school`, `/classes`, `/students`, `/users`, `/notices`, `/notices/index`, `/early-bell`, `/classes/{id}/attendance` | `charts` (Ring, Count), `tile`, `school-drawing` | "No attendance yet", "No notices yet" |
| People | `/people` (`?show=students`, `staff`, `parents`) | Admin | Rings with the used IDs, then one table with search, filters and a side panel for each person | Server: `/people/students`, `/users`, `/classes`, `/parent-links`, `/teacher-assignments`, `/subjects`, `/departments`, `/id-limits`. Actions: POST `/people`, PATCH and PUT `/users/{id}`, `/students/{id}` | `people-list`, `person-panel`, `add-person`, `child-picker`, `id-slip` | "Nobody has been entered yet" and how to add people |
| Add many people | `/people/import` (`?kind=student`, `teacher`, `parent`) | Admin | A preview of every line, with the reason beside each error | Action: POST `/people/import`, first without and then with `save` | `import-desk`, `id-slip` | What the file needs, and an example file |
| Classes | `/classes`, subjects: `?show=subjects`, one class: `?class=9-A&view=students`, `subjects`, `week` | Admin, teacher (own classes, read only) | A shelf of class registers. One opens as a book with three tabs | Server: `/classes`, `/students`, `/teacher-assignments`, `/subjects`, `/departments`, `/classes/{id}/students`, `/teachers`, `/timetable`, `/attendance`. Actions: `/classes`, `/subjects`, `/departments`, `/classes/{id}/subjects/{id}` | `class-form`, `class-subjects`, `subject-desk`, `timetable` | What to add first |
| Timetable | `/timetable` (`?class=9-A`; `?view=teachers`; `?view=substitutes&day=`) | Admin | The week of one class; periods where the chosen teacher is free are marked | Server: `/timetable`, `/classes`, `/subjects`, `/users`, `/teacher-assignments`, `/school/settings`, `/substitutions`. Actions: PUT, DELETE `/classes/{id}/timetable/{weekday}/{period}`, POST, DELETE `/substitutions` | `timetable-desk`, `substitute-desk` | Which step comes first, with its link |
| History | `/history` (`?kind=`, `by=`, `day=`, `before=`) | Admin | Who changed what, day by day | Server: `/history`, `/users` | None | "Nothing has changed yet" |
| Settings | `/settings` | Admin | School year, school days, bell times and logo | Server: `/school/settings`. Action: PUT the same. Browser: GET, POST, DELETE `/school/logo` | `settings-form`, `logo-form` | "No periods yet", "No logo yet" |
| Setup guide | `/setup`, linked from Settings and from Overview until all is done | Admin | Five steps, ticked from real counts | Server: `/setup` | None | It is the empty state of a new school |
| Notices | `/notices` (admin: `?for=all`, `parents`, `teachers`) | Admin, parent | The board, with the newest sheet largest | Server: `/notices`, `/classes`, and for the admin `/notices/index`. Browser: POST `/notices/upload`, DELETE `/notices/{id}` | `notice-board`, `upload-notice`, `side-panel`, `form` (Toast) | "An empty board" or "No notice says that" |
| Ask | `/ask` (`?q=` fills in a question, `?chat=` opens an old one) | All | The question on top, the newest answer right under it | Server: `/students` or `/classes` for the examples, `/chats/{id}`. Browser: POST `/assistant`, GET `/notices/{id}` | `ask-desk`, `route-ribbon`, `source-stamp`, `record-card` | Four example questions for this login |
| Early Bell | `/early-bell` (`?class=9-A`) | Teacher, admin | The students to check on today, strongest first | Server: `/early-bell`, `/classes`, `/classes/{id}/risk` (only the number of scored students) | `charts`, `trend-bars`, `side-panel` | "A quiet morning" or "Nothing to score yet" |
| Children | `/children` (`?child=`) | Parent | One child's attendance, results and day | Server: `/students`, `/classes`, `/subjects`, `/students/{id}/attendance`, `/students/{id}/results`, `/classes/{id}/timetable` | `tile`, `charts`, `day-line`, `attendance-months`, `timetable` | "No child is linked to your account yet" |

A parent's pages never hold a risk score or a hint of one. `parent.spec.ts` and the API test
`test_parent_privacy.py` check this.

## Shared parts

| Part | File in `web/components` | Use |
|---|---|---|
| Header of a school page | `page.tsx`: `Page` | `title`, `intro`, `top` (a line above), `mark`, `art` (a drawing on the right), `tabs` |
| Tabs, table | `page.tsx`: `Tabs`, `Register` | Tabs are links. On a phone the other columns move under the first. A cell can hold a `node` |
| Loading | `page.tsx`: `Waiting` | `shape`: `lines`, `glance`, `books` or `board`, like the page that comes |
| Empty | `empty.tsx`: `Empty` | `art`: `nest`, `board` or `register`, a title, and what to do next |
| Number tile | `tile.tsx`: `Tile` | A figure that is a link to where it comes from |
| Form field | `form.tsx`: `Field` | Label, hint and error, joined for screen readers |
| Search and filter | `form.tsx`: `SearchField`, `Choice` | They act while the person types |
| Problem of a whole form | `form.tsx`: `Problem` | The sentence that the API gave, read out at once |
| ID slip | `id-slip.tsx`: `IdSlip`, `CopyButton`, `PrintButton` | Login name and starting password, shown once. Printing leaves only the slips |
| Short message | `form.tsx`: `Toast` | Says that something was done, for 6 seconds |
| Side panel | `side-panel.tsx`: `SidePanel`, `Panel` | With its own button, or opened by other code |
| Charts | `charts.tsx` | `Count`, `LineChart`, `Columns`, `Ring`, `Progress`, `Spark`, `Status` |
| Movement | `motion.tsx`: `Reveal`, `Glider` | A part arrives when it is reached; the mark behind a choice slides |
| Logo | `wordmark.tsx`: `Symbol`, `Wordmark` | `plays` shows its animation once in a visit |
| The drawn school | `school-drawing.tsx` | `view` cuts out a part. `data-hour` on a parent sets morning, lesson, homework or evening. `birds` adds the flock |
| Stop the birds | `still-button.tsx`: `StillButton` | Needed on every picture with `birds` |
| Page part, page top | `public.tsx`: `Section`, `Opening` | `tone`: `paper`, `sky`, `mint` or `peach`. `Opening` has the school beside the title |
| Icons | `icons.tsx` | One style, 20 by 20 |

Forms that change school data use the server actions in `web/app/school-actions.ts`. Each has one fixed API
address and gives back the data or a sentence (`Done` in `lib/types.ts`), never an exception.

Looks in `web/app/globals.css`: `row-new`, `row-lit` (a changed line), `shakes` (a clash), `sheet`, `button`, `button-quiet`, `link`, `field`, `marker`, `stamp`, `ruled`,
`squared`, `felt`, `count`, `tick`. Colours for a login: `data-login`. Cloth of a class book: `data-cloth`.

Logo files: `web/public/brand` (symbol, with name, on dark, one colour), `web/app/icon.svg` (browser; nest and
book only, because the bird is too small there), `apple-icon.png` (phone) and `opengraph-image.png` (shared links).
