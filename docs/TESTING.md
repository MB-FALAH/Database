# Testing

The test suite runs with the built-in Node test runner. It is in
`backend/tests/` and it needs no MySQL server.

## Run the tests

```bash
npm test
```

or from the project root:

```bash
npm test
```

Expected result:

```
ℹ tests 13
ℹ pass 13
ℹ fail 0
```

## How the tests work

`backend/tests/api.test.js` starts the real Express app with
`supertest`-style requests over `http`, but it replaces the database pool.

`backend/tests/fakeDb.js` is an in-memory pool. Before the app loads,
`api.test.js` puts this fake pool into `require.cache` for `backend/db.js`.
The app then calls `execute(sql, params)` against the fake data instead of
MySQL.

The fake pool:

- Holds small sample rows: two departments, two students, one instructor,
  two courses, one enrollment and no grades.
- Matches each SQL string the controllers send.
- Throws `Fake DB: unhandled query: ...` if a query changes and the fake does
  not know it. A changed query shows up as a test failure, not a silent pass.

## What the 13 tests cover

| Area | Checks |
|------|--------|
| Health | `GET /api/health` returns `200` and `status: "ok"` |
| Unknown route | Unknown path returns `404` with a JSON `error` |
| Departments | List, create, read, update, delete |
| Students | CRUD, required fields, email format, department check |
| Instructors | CRUD and department check |
| Courses | CRUD, credit-hour check, department check |
| Enrollments | CRUD, student and course checks, duplicate guard |
| Grades | CRUD, allowed grade set, duplicate per-enrollment guard |
| Reports | Student performance with GPA, course enrollment, department summary |

## Manual checks

### 1. API smoke test with the server running

```bash
npm start
curl http://127.0.0.1:3000/api/health
curl http://127.0.0.1:3000/api/students
curl http://127.0.0.1:3000/api/reports/department-summary
```

### 2. Dashboard flow

Open `http://127.0.0.1:3000/dashboard.html` and check:

1. The health pill says "API online".
2. Add a student with a department. The table shows the row.
3. Add a course, then enroll the student in it.
4. Enter a grade. The GPA in the student report changes.
5. Try a bad email and a second grade for the same enrollment. Both show a
   red message from the API.

### 3. Database check with XAMPP MySQL

```bash
npm run db:init
npm run db:check     # SELECT COUNT(*) AS n FROM Student through backend/db.js
C:/xampp/mysql/bin/mysql.exe -u root moraa_university -e "SELECT COUNT(*) AS n FROM Student;"
C:/xampp/mysql/bin/mysql.exe -u root moraa_university -e "SHOW FULL TABLES;"
C:/xampp/mysql/bin/mysql.exe -u root moraa_university -e "CALL sp_StudentGPA(1);"
```

## Test data rules

- Use email addresses that are not in `sample_data.sql`.
- Delete records you create, or use a separate database (`DB_NAME=moraa_test`)
  when you test against real MySQL.
- The tests do not touch a real database, so they are safe to run at any time.

## What the tests do not cover

- Real MySQL behaviour: `AUTO_INCREMENT`, unique keys and foreign-key errors
  are simulated, not executed.
- Browser rendering. The dashboard is checked by hand.
- Load and performance. The dataset is small.
