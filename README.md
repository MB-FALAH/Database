# Kateb University Database System

A complete database project for a university records system. It covers the
whole database lifecycle: planning, requirements, design, physical design,
normalization, implementation, testing, operation, maintenance and
conclusion. Six tables hold departments, students, instructors, courses,
enrollments and grades. A Node.js API and a web dashboard use them.

## Quick start

```bash
npm install                 # installs the backend packages
cp backend/.env.example backend/.env   # then set your MySQL password
npm run db:init             # creates the database and loads sample data
npm start                   # http://127.0.0.1:3000
```

Open `http://127.0.0.1:3000/` for the landing page and
`http://127.0.0.1:3000/dashboard.html` for the dashboard.

With Docker, no local MySQL is needed:

```bash
docker compose up --build
```

The API is on `http://127.0.0.1:3000` and MySQL on host port `3307`.

Run the tests (no database needed):

```bash
npm test
```

## Project layout

```
backend/            Express API
  app.js            middleware, routes, static files
  server.js         starts the server
  db.js             mysql2 connection pool
  controllers/      one file for each entity and for reports
  routes/           one router for each entity
  middleware/       request log, 404 and error handler
  utils/            validation helpers
  scripts/initDb.js creates the schema and loads sample data
  tests/            Node test runner suite with a fake pool
database/
  schema.sql        tables, keys and indexes
  sample_data.sql   sample rows
  backup.sql        backup note
frontend/
  index.html        landing page
  dashboard.html    records and reports
  css/styles.css    styles
  js/api.js         fetch wrapper
  js/dashboard.js   dashboard logic
docs/               normalization, API, testing, maintenance
diagrams/           ER diagram
scripts/            backup.sh and restore.sh
```

## The ten lifecycle stages

| # | Stage | Where it lives |
|---|-------|----------------|
| 1 | Planning | `README.md` (this file): scope, users, goals |
| 2 | Requirements | `README.md` - requirements list below |
| 3 | Conceptual design | `diagrams/ERD.md` - entities and relationships |
| 4 | Logical and physical design | `database/schema.sql` - tables, types, keys, indexes |
| 5 | Normalization | `docs/NORMALIZATION.md` - 1NF to 3NF with examples |
| 6 | Implementation | `backend/` (API) and `frontend/` (UI) |
| 7 | Testing | `docs/TESTING.md` and `backend/tests/api.test.js` |
| 8 | Operation | `docs/MAINTENANCE.md` sections 2 and 5; `Dockerfile`, `docker-compose.yml` |
| 9 | Maintenance | `docs/MAINTENANCE.md` sections 3, 4, 7 and 9; `scripts/backup.sh`, `scripts/restore.sh` |
| 10 | Conclusion | `README.md` - results and limits below |

### 1. Planning

Who uses the system:

- **Registrar**: adds students, courses and enrollments.
- **Lecturer**: enters grades.
- **Department head**: reads reports for their department.

Goal: replace separate spreadsheets with one consistent record of students,
courses, enrollments and grades, with reports that are always current.

### 2. Requirements

Functional:

1. Keep a list of departments.
2. Add, change and remove students, with a department for each.
3. Add, change and remove instructors.
4. Add, change and remove courses with credit hours.
5. Enroll a student in a course for a semester and year.
6. Enter one grade for each enrollment.
7. Show student performance with GPA.
8. Show the students enrolled in a course.
9. Show a summary for each department.

Non-functional:

- The data must be consistent: no orphan rows, no duplicate enrollments.
- The API must reject bad input with a clear message.
- Queries must be safe from SQL injection.
- The interface must work on a phone and on a desktop.

### 3. Conceptual design

Six entities. See `diagrams/ERD.md`.

- One department has many students, many instructors and many courses.
- One student has many enrollments.
- One course has many enrollments.
- One enrollment has zero or one grade.

### 4. Design and physical design

`database/schema.sql` uses `INT AUTO_INCREMENT` keys, `VARCHAR` text fields,
`UNIQUE` on emails and department names, a `CHECK` on credit hours, and
indexes on `Student.DeptID` and `Course.DeptID`.

### 5. Normalization

The schema is in third normal form. `docs/NORMALIZATION.md` walks from one
wide sheet to the six tables and explains each step.

### 6. Implementation

- REST API under `/api`: `departments`, `students`, `instructors`, `courses`,
  `enrollments`, `grades` and `reports`. Each entity has full CRUD.
- Every SQL statement uses `?` placeholders.
- Errors return JSON `{ "error": "..." }` with `400`, `404` or `500`.
- The dashboard calls the same API in the browser.
- See `docs/API.md` for every route and field.

### 7. Testing

13 automated tests cover health, 404, CRUD for all six tables, validation,
foreign keys, allowed grades, duplicate guards and the three reports.

```bash
npm test
# ℹ tests 13  ℹ pass 13  ℹ fail 0
```

The tests inject an in-memory pool, so they run without MySQL. Details in
`docs/TESTING.md`.

### 8. Operation

`npm start`, or `docker compose up --build`. The API listens on `3000`, logs
each request, and serves the frontend from the same port. Health check:
`GET /api/health`.

### 9. Maintenance

- `scripts/backup.sh` writes a timestamped `mysqldump` to `backups/`.
- `scripts/restore.sh` restores a dump.
- `docs/MAINTENANCE.md` covers schedule, restore tests, logs, schema changes
  and common problems.

### 10. Conclusion

The system meets the requirements. A user can add records, enroll students,
enter grades and read live reports. The schema is normalized, the API is safe
against injection, and the project has tests, backups and operating notes.

Limits: there is no login or role system, so anyone who can reach the API can
change data. Courses do not have a teacher column; instructors link to
departments only. Reports compute the GPA in JavaScript, not in SQL.

## npm scripts

| Command | Action |
|---------|--------|
| `npm install` | Install the backend packages |
| `npm start` | Start the API and the web pages |
| `npm run dev` | Start with file watching |
| `npm test` | Run the 13 tests |
| `npm run db:init` | Create the schema and load sample data (safe to repeat) |
| `npm run backup` | Dump the database to `backups/` |
| `npm run restore` | Restore the newest dump |

## Grade points

| Grade | A | A- | B+ | B | B- | C+ | C | C- | D | F |
|-------|---|----|----|---|----|----|---|----|---|----|
| Points | 4.0 | 3.75 | 3.5 | 3.0 | 2.75 | 2.5 | 2.0 | 1.75 | 1.0 | 0.0 |

GPA is the credit-weighted average over graded courses.

## Repository

https://github.com/MB-FALAH/Database
