# Normalization and Database Standards

This document shows how the schema in `database/schema.sql` moves from an
un-normalized design to third normal form (3NF), then lists the physical
standards that the schema applies.

## 1. Starting point: one wide sheet

The first design stored everything in one table:

| StudentID | StudentName | Email | Phone | DeptName | Courses | Grades |
|-----------|-------------|-------|-------|----------|---------|--------|
| 1 | Ahmad Mahmoudi | ahmad@moraa.edu.af | 0700... | Computer Science | Database Systems, Computer Networks | A, B+ |

This sheet has three problems:

- A student with two courses repeats the name, email, phone and department.
- A grade belongs to one course. It has no meaning at the student level.
- The list "Database Systems, Computer Networks" is not atomic.

## 2. First normal form (1NF)

**Rule:** every column holds one value, and every row is unique.

Changes:

- Each course and each grade moves to its own row.
- The course list column is removed.

Result:

| StudentID | StudentName | Email | DeptName | CourseName | Grade |
|-----------|-------------|-------|----------|------------|-------|
| 1 | Ahmad Mahmoudi | ahmad@moraa.edu.af | Computer Science | Database Systems | A |
| 1 | Ahmad Mahmoudi | ahmad@moraa.edu.af | Computer Science | Computer Networks | B+ |

The key is now `(StudentID, CourseName)`.

## 3. Second normal form (2NF)

**Rule:** no non-key column depends on only part of a composite key.

In the table above, `StudentName`, `Email` and `DeptName` depend on
`StudentID` alone, not on the full key `(StudentID, CourseName)`.

Changes:

- `Student(StudentID, FirstName, LastName, Email, Phone, DeptID)` holds
  student data.
- `Course(CourseID, CourseName, CreditHours, DeptID)` holds course data.
- `Enrollment(StudentID, CourseID, Semester, Year)` links them.
- The grade moves to `Grade(EnrollID, GradeValue)`.

Now every non-key column depends on the whole key of its table.

## 4. Third normal form (3NF)

**Rule:** no non-key column depends on another non-key column.

`DeptName` in `Student` depends on `DeptID`, not on `StudentID`. The same
department name is repeated for every student and every course. That is a
transitive dependency.

Changes:

- `Department(DeptID, DeptName)` is its own table.
- `Student.DeptID`, `Instructor.DeptID` and `Course.DeptID` become foreign
  keys.
- `Grade` stays in its own table, because one enrollment has at most one grade
  and a grade can be added later.

## 5. Final schema

Six tables:

| Table | Primary key | Foreign keys | Other keys |
|-------|-------------|--------------|------------|
| `Department` | `DeptID` | - | unique `DeptName` |
| `Student` | `StudentID` | `DeptID -> Department` | unique `Email` |
| `Instructor` | `InstructorID` | `DeptID -> Department` | unique `Email` |
| `Course` | `CourseID` | `DeptID -> Department` | check `CreditHours > 0` |
| `Enrollment` | `EnrollID` | `StudentID -> Student`, `CourseID -> Course` | unique `(StudentID, CourseID, Semester, Year)` |
| `Grade` | `GradeID` | `EnrollID -> Enrollment` | unique `EnrollID`, check allowed grades |

## 6. Why each table is in 3NF

- **Department**: one key, one attribute. `DeptName` is unique.
- **Student**: all attributes describe the student only. `DeptName` is gone.
- **Instructor**: all attributes describe the instructor only.
- **Course**: `CreditHours` describes the course. Department data is in the
  department table.
- **Enrollment**: `Semester` and `Year` describe one student in one course.
  `Grade` is not here, so a new enrollment has no grade row yet.
- **Grade**: `GradeValue` depends on the enrollment and nothing else.

## 7. Physical standards applied

| Standard | Implementation |
|----------|----------------|
| Storage engine | `ENGINE=InnoDB` on all six tables. |
| Character set | `utf8mb4` / `utf8mb4_unicode_ci` on the database and every table. |
| Primary keys | Named `PRIMARY KEY` on every table. |
| Foreign keys | Named `fk_*` with `ON DELETE RESTRICT ON UPDATE CASCADE`; `Grade -> Enrollment` uses `ON DELETE CASCADE`. |
| NOT NULL | Required columns are `NOT NULL`. `Phone` is the only optional student field. |
| UNIQUE | Emails, department names, the enrollment term and the grade per enrollment. |
| CHECK | Positive credit hours, allowed grade set, year range, email shape. |
| Indexes | Every foreign-key column, plus `(Semester, Year)` and `GradeValue`. |
| Audit columns | `created_at` and `updated_at` (auto-updated) on every table. |
| Naming | Existing entity and key names follow the Word specification; new objects use snake_case. |

## 8. Reporting objects

`database/constraints.sql` adds:

- `vw_StudentPerformance`: one row per student with courses enrolled, courses
  graded, graded credits and credit-weighted GPA.
- `vw_CourseEnrollment`: course, term, student name and grade in one list.
- `vw_DepartmentSummary`: student, instructor and course counts per department.
- `sp_StudentGPA(studentId)`: returns the GPA row for one student.
- `trg_grade_before_insert` / `trg_grade_before_update`: trim and uppercase
  `GradeValue` before the CHECK constraint runs.

The API does not depend on these objects. They exist for MySQL Workbench users
and for SQL reports, and they give the same GPA result as the API.

## 9. Indexing and performance

- `idx_student_dept`, `idx_instructor_dept` and `idx_course_dept` support the
  department joins and the department summary.
- `idx_enrollment_student` and `idx_enrollment_course` support the student and
  course reports.
- `idx_enrollment_term` supports term filters.
- `uq_grade_enrollment` is a unique index, so the enrollment-to-grade join uses
  an index and a second grade is rejected by the database.
- The report views use `LEFT JOIN`, so a student or course with no enrollment
  still appears.
- The API selects explicit columns only. It never uses `SELECT *`, so it does
  not read the audit columns it does not need.

Check a plan with:

```sql
EXPLAIN SELECT s.StudentID, s.FirstName, s.LastName
FROM Student s JOIN Department d ON d.DeptID = s.DeptID
WHERE s.DeptID = 1;
```

## 10. Deliberate limits

The schema has no `Course.InstructorID` column. The Word specification links
instructors to departments only. If a course needs a teacher later, add
`InstructorID` to `Course` with a foreign key. That column would still keep the
table in 3NF.
