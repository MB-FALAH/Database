# Moraa University Database System

A complete database project for a university records system. It covers the
whole database lifecycle from the course Word specification: planning,
requirements, design, physical design, normalization, implementation, testing,
operation, maintenance and conclusion. Six tables hold departments, students,
instructors, courses, enrollments and grades. A Node.js API and a web dashboard
use them.

The authoritative specification is the attached Word document. This project
follows its physical design (six entities, same keys) and the ten lifecycle
stages.

## Quick start (XAMPP on Windows)

XAMPP MySQL must run (default user `root`, empty password).

```bash
# 1. Install the backend packages
npm install

# 2. Create and fill the database with the XAMPP CLI
"C:/xampp/mysql/bin/mysql.exe" -u root -e "CREATE DATABASE IF NOT EXISTS moraa_university CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
"C:/xampp/mysql/bin/mysql.exe" -u root moraa_university < database/schema.sql
"C:/xampp/mysql/bin/mysql.exe" -u root moraa_university < database/constraints.sql
"C:/xampp/mysql/bin/mysql.exe" -u root moraa_university < database/sample_data.sql

# 3. Prove the Node.js pool can read the database
npm run db:check

# 4. Start the API and the web pages
npm start
```

Open `http://127.0.0.1:3000/` for the landing page and
`http://127.0.0.1:3000/dashboard.html` for the dashboard.

`npm run db:init` does steps 2 and 3 (schema, constraints, sample data) through
the Node.js driver. Both methods produce the same database.

With Docker, no local MySQL is needed:

```bash
docker compose up --build
```

The API is on `http://127.0.0.1:3000` and MySQL on host port `3307`.

Run the API tests (no database needed):

```bash
npm test
```

## Database tools

| Tool | Where | Notes |
|------|-------|-------|
| MySQL Server 26.10.0 | `C:\Program Files\MySQL\MySQL Server 26.10\` | Runs on port `3307`, next to XAMPP MariaDB on `3306`. User `root`, password `1234`. |
| MySQL Workbench 26.10.1 | `C:\Program Files\MySQL\MySQL Workbench\` | This version has no Reverse Engineer wizard and no model editor, so it cannot open a `.mwb` file. |
| MySQL Workbench 8.0 CE | `C:\Program Files\MySQL\MySQL Workbench 8.0 CE\` | Has the Reverse Engineer wizard and the model editor. This build makes the `.mwb` file. |

- The database `moraa_university` was migrated from XAMPP MariaDB to MySQL Server
  26.10 on port `3307`. The backend `.env` uses `DB_PORT=3307` and
  `DB_PASSWORD=1234`.
- MySQL Workbench 26.10 removed Reverse Engineer. The model file in `diagrams/`
  is made by MySQL Workbench 8.0 CE, which reads the live database and saves the
  file with its own saver. A script starts that work.
- The project folder was renamed from `KKateb_University_DB_System` to
  `Moraa_University_DB_System`. All paths in this file use the new name.
- The project repository is <https://github.com/MB-FALAH/Database> (branch
  `main`).

## EER Diagram

| File | Use |
|------|-----|
| `diagrams/Moraa_University_Model.mwb` | Editable model. Open it with a MySQL Workbench that has a model editor (8.0 or 8.0 CE). Change table positions, colors and notes, then save. |
| `diagrams/Moraa_University_ERD.png` | PNG export of the same model, for reports. |
| `scripts/reverse_engineer_mwb.py` | Runs inside MySQL Workbench 8.0 CE. Reads the live schema and saves the `.mwb` file. |
| `scripts/render_mwb_png.py` | Reads the `.mwb` file and writes the PNG. |
| `scripts/check_mwb.py` | Reads the `.mwb` file and prints its tables, keys, boxes and any broken link. |

The model holds the six tables, all 36 columns, the primary keys, the unique
keys, the six foreign keys and one diagram with one box for each table. The
boxes sit in three columns and four rows, so no two boxes overlap.

The file is native. MySQL Workbench 8.0 CE reads the live schema with its own
Reverse Engineer engine, builds the diagram, and writes the file with its own
saver (`Workbench.saveModelAs`). The format is the format Workbench expects, so
you can open the file, drag the boxes, change the colors, add notes and save.

```bash
# make the model with Workbench 8.0 CE (Workbench runs the script, then quits)
"C:\Program Files\MySQL\MySQL Workbench 8.0 CE\MySQLWorkbench.exe" \
  --run-script "D:\Moraa_University_DB_System\scripts\reverse_engineer_mwb.py" \
  --quit-when-done

# check the model: tables, columns, keys, boxes, broken links
python scripts/check_mwb.py diagrams/Moraa_University_Model.mwb

# make the PNG from the model
python scripts/render_mwb_png.py diagrams/Moraa_University_Model.mwb diagrams/Moraa_University_ERD.png
```

The script uses host `127.0.0.1`, port `3307`, user `root` and password `1234`.
Change the constants at the top of the file to use other values. The script
writes a log to `scripts/_reverse_engineer.log`. `render_mwb_png.py` needs
Pillow (`pip install pillow`).

Note: the installed MySQL Workbench 26.10.1 is built on MySQL Shell and has no
model editor. It opens `.mwb` files only as an unknown file type. To edit the
model, use MySQL Workbench 8.0 CE and double-click the `.mwb` file. The file
uses the Workbench model format version 1.4.4.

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
  scripts/checkConnection.js  SELECT COUNT(*) through the app pool
  tests/            Node test runner suite with a fake pool
database/
  schema.sql        tables, keys, foreign keys, checks, indexes, audit columns
  constraints.sql   report views, GPA stored procedure, grade triggers
  sample_data.sql   Afghan sample rows
  backup.sql        backup note
frontend/
  index.html        landing page
  dashboard.html    records and reports
  css/styles.css    styles
  js/api.js         fetch wrapper
  js/dashboard.js   dashboard logic
docs/               normalization, API, testing, maintenance
diagrams/           ER diagram: ERD.md, Moraa_University_Model.mwb, Moraa_University_ERD.png
scripts/            backup.sh, restore.sh, reverse_engineer_mwb.py, render_mwb_png.py, check_mwb.py
```

## Database standards (all applied in `database/schema.sql`)

| Standard | How it is met |
|----------|----------------|
| Engine / charset | Every table is `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`. |
| Primary keys | One named `PRIMARY KEY` per table (`DeptID`, `StudentID`, `InstructorID`, `CourseID`, `EnrollID`, `GradeID`). |
| Foreign keys | Named `fk_*` constraints with `ON DELETE RESTRICT ON UPDATE CASCADE`; `Grade` uses `ON DELETE CASCADE` from `Enrollment`. |
| NOT NULL | Required columns are `NOT NULL` (names, email, department, credits, semester, year, grade). |
| UNIQUE | `uq_student_email`, `uq_instructor_email`, `uq_department_name`, `uq_enrollment_term`, `uq_grade_enrollment`. |
| CHECK | `chk_course_credits`, `chk_grade_value`, `chk_enrollment_year`, `chk_student_email`, `chk_instructor_email`. |
| Indexes | `idx_student_dept`, `idx_instructor_dept`, `idx_course_dept`, `idx_enrollment_student`, `idx_enrollment_course`, `idx_enrollment_term`, `idx_grade_value`. |
| Audit columns | `created_at` and `updated_at` on all six tables. |
| Normalization | 1NF, 2NF, 3NF; details in `docs/NORMALIZATION.md`. |
| Safe queries | Explicit column lists and `?` placeholders in every controller; no `SELECT *`. |
| Reporting objects | Views `vw_StudentPerformance`, `vw_CourseEnrollment`, `vw_DepartmentSummary`; procedure `sp_StudentGPA`; triggers `trg_grade_before_insert` and `trg_grade_before_update`. |

Table and column names keep the PascalCase form of the Word specification so
the six entities and the API stay compatible. New database objects (audit
columns, indexes, constraints, views, procedures, triggers) use snake_case.

## Sample data

`database/sample_data.sql` uses Afghan names only:

- Departments: Computer Science, Business Administration, Civil Engineering.
- Students: Ahmad Mahmoudi, Ali Rezaei, Fatima Noori, Omar Ahmadi,
  Zahra Karimi, Hassan Mohammadi, Mariam Rahimi, Najibullah Anwari.
- Instructors: Dr. Khalil Ahmadzai, Dr. Sima Anwari, Dr. Qari Naeemi.
- Courses: Database Systems, Marketing, Computer Networks,
  Structural Engineering.
- Ten enrollments for Fall 2026 with ten grades from the allowed set.

Emails use the `@moraa.edu.af` domain.

## The ten lifecycle stages

| # | Stage | Where it lives |
|---|-------|----------------|
| 1 | Database planning | `README.md` - purpose, users, goals |
| 2 | System definition and requirements | `README.md` - functional and non-functional requirements |
| 3 | Database design (conceptual) | `diagrams/ERD.md` - six entities and relationships |
| 4 | Physical design (SQL schema) | `database/schema.sql`, `database/constraints.sql` |
| 5 | Normalization | `docs/NORMALIZATION.md` - 1NF to 3NF |
| 6 | Implementation | `backend/` (API), `frontend/` (UI), `database/sample_data.sql` |
| 7 | Testing and evaluation | `docs/TESTING.md`, `backend/tests/api.test.js` |
| 8 | Operation | `docs/MAINTENANCE.md` sections 2 and 5; `Dockerfile`, `docker-compose.yml` |
| 9 | Maintenance and evolution | `docs/MAINTENANCE.md` sections 3, 4, 7, 8; `scripts/backup.sh`, `scripts/restore.sh` |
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
- Backups and a restore path must exist.

### 3. Conceptual design

Six entities. See `diagrams/ERD.md`.

- One department has many students, many instructors and many courses.
- One student has many enrollments.
- One course has many enrollments.
- One enrollment has zero or one grade.

### 4. Design and physical design

`database/schema.sql` uses `INT AUTO_INCREMENT` keys, `VARCHAR` text fields,
`UNIQUE` natural keys, foreign keys with delete and update rules, `CHECK`
constraints, indexes on foreign keys, and `created_at` / `updated_at` audit
columns. `database/constraints.sql` adds views, the GPA procedure and grade
triggers.

### 5. Normalization

The schema is in third normal form. `docs/NORMALIZATION.md` walks from one
wide sheet to the six tables and explains each step and each constraint.

### 6. Implementation

- REST API under `/api`: `departments`, `students`, `instructors`, `courses`,
  `enrollments`, `grades` and `reports`. Each entity has full CRUD.
- Every SQL statement uses `?` placeholders and explicit column names.
- Errors return JSON `{ "error": "..." }` with `400`, `404` or `500`.
- The dashboard calls the same API in the browser.
- See `docs/API.md` for every route and field.

### 7. Testing

13 automated tests cover health, 404, CRUD for all six tables, validation,
foreign keys, allowed grades, duplicate guards and the three reports.

```bash
npm test
# tests 13  pass 13  fail 0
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
- `docs/MAINTENANCE.md` covers schedule, restore tests, logs, indexing,
  performance, schema changes and common problems.

### 10. Conclusion

The system meets the requirements. A user can add records, enroll students,
enter grades and read live reports. The schema is normalized and follows the
MySQL standards above. The API is safe against injection, and the project has
tests, backups and operating notes.

Limits: there is no login or role system, so anyone who can reach the API can
change data. Courses do not have a teacher column; instructors link to
departments only. Reports compute the GPA in JavaScript, and the SQL view and
procedure provide the same result for database users.

## npm scripts

| Command | Action |
|---------|--------|
| `npm install` | Install the backend packages |
| `npm start` | Start the API and the web pages |
| `npm run dev` | Start with file watching |
| `npm test` | Run the 13 tests |
| `npm run db:init` | Create the schema, objects and sample data (safe to repeat) |
| `npm run db:check` | Print `SELECT COUNT(*)` through the app pool |
| `npm run backup` | Dump the database to `backups/` |
| `npm run restore` | Restore the newest dump |

## Grade points

| Grade | A | A- | B+ | B | B- | C+ | C | C- | D | F |
|-------|---|----|----|---|----|----|---|----|---|----|
| Points | 4.0 | 3.75 | 3.5 | 3.0 | 2.75 | 2.5 | 2.0 | 1.75 | 1.0 | 0.0 |

GPA is the credit-weighted average over graded courses.

## Repository

https://github.com/MB-FALAH/Database
