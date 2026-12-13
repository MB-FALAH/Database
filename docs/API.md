# API Reference

Base URL: `http://127.0.0.1:3000/api`

All requests and responses use JSON. Send `Content-Type: application/json` on
`POST` and `PUT`. All queries use parameter placeholders, so values are never
put into SQL text.

## Response rules

| Status | When |
|--------|------|
| `200` | Read or update succeeded |
| `201` | Record created |
| `204` | Record deleted (no body) |
| `400` | Bad input, failed validation, or a foreign key does not exist |
| `404` | Record or route not found |
| `500` | Server error |

Errors always look like this:

```json
{ "error": "Student not found." }
```

## Health

### `GET /api/health`

```json
{ "status": "ok", "service": "moraa-university-api", "time": "2026-12-13T20:00:00.000Z" }
```

## Resource pattern

Each resource below has the same five routes:

| Method | Path | Body | Result |
|--------|------|------|--------|
| `GET` | `/api/<resource>` | - | Array of records |
| `GET` | `/api/<resource>/:id` | - | One record, or `404` |
| `POST` | `/api/<resource>` | fields | `201` with the new record |
| `PUT` | `/api/<resource>/:id` | fields | `200` with the updated record |
| `DELETE` | `/api/<resource>/:id` | - | `204`, or `404` |

An `:id` that is not a positive integer returns `400`.

## Departments

`/api/departments`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `DeptID` | integer | read-only | Primary key |
| `DeptName` | string | yes | Max 100, unique |

```bash
curl -X POST http://127.0.0.1:3000/api/departments \
  -H "Content-Type: application/json" \
  -d '{"DeptName":"Computer Science"}'
```

## Students

`/api/students`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `StudentID` | integer | read-only | Primary key |
| `FirstName` | string | yes | Max 50 |
| `LastName` | string | yes | Max 50 |
| `Email` | string | yes | Must be valid, unique |
| `Phone` | string | no | Max 20 |
| `DeptID` | integer | yes | Must exist in `Department` |

Read routes return `DeptName` too.

```bash
curl -X POST http://127.0.0.1:3000/api/students \
  -H "Content-Type: application/json" \
  -d '{"FirstName":"Ahmad","LastName":"Mahmoudi","Email":"ahmad@moraa.edu.af","Phone":"0700100001","DeptID":1}'
```

## Instructors

`/api/instructors`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `InstructorID` | integer | read-only | Primary key |
| `Name` | string | yes | Max 100 |
| `Email` | string | yes | Must be valid, unique |
| `DeptID` | integer | yes | Must exist in `Department` |

## Courses

`/api/courses`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `CourseID` | integer | read-only | Primary key |
| `CourseName` | string | yes | Max 100 |
| `CreditHours` | integer | yes | Greater than 0 |
| `DeptID` | integer | yes | Must exist in `Department` |

## Enrollments

`/api/enrollments`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `EnrollID` | integer | read-only | Primary key |
| `StudentID` | integer | yes | Must exist in `Student` |
| `CourseID` | integer | yes | Must exist in `Course` |
| `Semester` | string | yes | Max 20, for example `Fall` |
| `Year` | integer | yes | Positive |

The pair `(StudentID, CourseID, Semester, Year)` must be unique. A duplicate
returns `400`.

## Grades

`/api/grades`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `GradeID` | integer | read-only | Primary key |
| `EnrollID` | integer | yes | Must exist in `Enrollment`, unique |
| `GradeValue` | string | yes | One of `A, A-, B+, B, B-, C+, C, C-, D, F` |

An enrollment can have one grade. A second grade for the same enrollment
returns `400`.

## Reports

### `GET /api/reports/student-performance/:studentId`

GPA uses grade points: A 4.0, A- 3.75, B+ 3.5, B 3.0, B- 2.75, C+ 2.5,
C 2.0, C- 1.75, D 1.0, F 0.0. GPA is credit-weighted over graded courses.
`gpa` is `null` when the student has no grades.

```json
{
  "student": { "StudentID": 1, "FirstName": "Ahmad", "LastName": "Mahmoudi", "Email": "ahmad@moraa.edu.af" },
  "summary": { "courses": 2, "gradedCourses": 1, "gradedCredits": 3, "gpa": 3.5 },
  "enrollments": [
    {
      "EnrollID": 1,
      "CourseID": 1,
      "CourseName": "Database Systems",
      "CreditHours": 3,
      "Semester": "Fall",
      "Year": 2026,
      "GradeValue": "B+"
    }
  ]
}
```

`404` if the student does not exist, `400` if the id is not a positive integer.

### `GET /api/reports/course-enrollment/:courseId`

```json
{
  "course": { "CourseID": 1, "CourseName": "Database Systems", "CreditHours": 3 },
  "enrollmentCount": 1,
  "students": [
    {
      "EnrollID": 1,
      "Semester": "Fall",
      "Year": 2026,
      "StudentID": 1,
      "StudentName": "Ahmad Mahmoudi",
      "GradeValue": "B+"
    }
  ]
}
```

`404` if the course does not exist.

### `GET /api/reports/department-summary`

```json
[
  {
    "DeptID": 1,
    "DeptName": "Computer Science",
    "StudentCount": 12,
    "InstructorCount": 4,
    "CourseCount": 6
  }
]
```

## Database objects used by reports

SQL users can read the same results from MySQL Workbench:

| Object | Purpose |
|--------|---------|
| `vw_StudentPerformance` | Courses, graded credits and credit-weighted GPA for each student |
| `vw_CourseEnrollment` | Enrollment list with student name and grade for each course |
| `vw_DepartmentSummary` | Student, instructor and course counts per department |
| `sp_StudentGPA(studentId)` | One row with the GPA for a student |
| `trg_grade_before_insert` | Trims and uppercases `GradeValue` before insert |
| `trg_grade_before_update` | Trims and uppercases `GradeValue` before update |

```sql
CALL sp_StudentGPA(1);
SELECT * FROM vw_DepartmentSummary;
```

## Status code examples

```bash
# 400 - missing field
curl -X POST http://127.0.0.1:3000/api/students \
  -H "Content-Type: application/json" \
  -d '{"FirstName":"Ahmad"}'
# {"error":"LastName is required (max 50 characters)."}

# 400 - bad foreign key
# {"error":"Department does not exist."}

# 404 - unknown record
curl http://127.0.0.1:3000/api/students/9999
# {"error":"Student not found."}

# 404 - unknown route
curl http://127.0.0.1:3000/api/nothing
# {"error":"Route not found: GET /api/nothing"}
```
