# Normalization

This document shows how the schema in `database/schema.sql` moves from an
un-normalized design to third normal form (3NF).

## 1. Starting point: one wide sheet

The first design stored everything in one table:

| StudentID | StudentName | Email | Phone | DeptName | Courses | Grades |
|-----------|-------------|-------|-------|----------|---------|--------|
| 1 | Alice Ahmadi | alice@kateb.edu | 0700... | Computer Science | Database Systems, Networks | A, B+ |

This sheet has three problems:

- A student with two courses repeats the name, email, phone and department.
- A grade belongs to one course. It has no meaning at the student level.
- The list "Database Systems, Networks" is not atomic.

## 2. First normal form (1NF)

**Rule:** every column holds one value, and every row is unique.

Changes:

- Each course and each grade moves to its own row.
- The course list column is removed.

Result:

| StudentID | StudentName | Email | DeptName | CourseName | Grade |
|-----------|-------------|-------|----------|------------|-------|
| 1 | Alice | alice@kateb.edu | Computer Science | Database Systems | A |
| 1 | Alice | alice@kateb.edu | Computer Science | Networks | B+ |

The key is now `(StudentID, CourseName)`.

## 3. Second normal form (2NF)

**Rule:** no non-key column depends on only part of a composite key.

In the table above, `StudentName`, `Email` and `DeptName` depend on
`StudentID` alone, not on the full key `(StudentID, CourseName)`.

Changes:

- `Student(StudentID, StudentName, Email, DeptName)` holds student data.
- `Course(CourseID, CourseName, CreditHours)` holds course data.
- `Enrollment(StudentID, CourseID, Grade)` links them.

Now `Grade` depends on the full enrollment key.

## 4. Third normal form (3NF)

**Rule:** no non-key column depends on another non-key column.

`DeptName` in `Student` depends on `DeptID`, not on `StudentID`. The same
department name is repeated for every student and every course. That is a
transitive dependency.

Changes:

- `Department(DeptID, DeptName)` is its own table.
- `Student.DeptID` and `Course.DeptID` become foreign keys.
- `Instructor(DeptID)` also points to `Department`.
- `Grade` moves out of `Enrollment` into its own table, because one enrollment
  has at most one grade and a grade can be added later.

## 5. Final schema

Six tables:

| Table | Primary key | Foreign keys |
|-------|-------------|--------------|
| `Department` | `DeptID` | - |
| `Student` | `StudentID` | `DeptID -> Department` |
| `Instructor` | `InstructorID` | `DeptID -> Department` |
| `Course` | `CourseID` | `DeptID -> Department` |
| `Enrollment` | `EnrollID` | `StudentID -> Student`, `CourseID -> Course` |
| `Grade` | `GradeID` | `EnrollID -> Enrollment` |

## 6. Why each table is in 3NF

- **Department**: one key, one attribute. `DeptName` is unique.
- **Student**: all attributes describe the student only. `DeptName` is gone.
- **Instructor**: all attributes describe the instructor only.
- **Course**: `CreditHours` describes the course. Department data is in the
  department table.
- **Enrollment**: `Semester` and `Year` describe one student in one course.
  `Grade` is not here, so a new enrollment has no grade row yet.
- **Grade**: `GradeValue` depends on the enrollment and nothing else.

## 7. Constraints that keep the data correct

- `Student.Email` is unique.
- `Instructor.Email` is unique.
- `Department.DeptName` is unique.
- `Course.CreditHours` must be greater than zero (`CHECK`).
- `Enrollment` has `UNIQUE(StudentID, CourseID, Semester, Year)`. A student
  cannot take the same course twice in one term.
- `Grade.EnrollID` is unique. One grade per enrollment.
- Foreign keys stop orphan rows.

## 8. Deliberate limits

The schema has no `Course.InstructorID` column. The project scope links
instructors to departments only. If a course needs a teacher later, add
`InstructorID` to `Course` with a foreign key. That column would still keep
the table in 3NF.

Indexes `idx_student_dept` and `idx_course_dept` support the department joins
used in the reports.
