-- Moraa University Database System - reporting objects and rule enforcement
--
-- Core constraints (primary keys, foreign keys, UNIQUE keys, CHECK constraints
-- and indexes) are declared in database/schema.sql. This file adds the objects
-- the requirement analysis asks for: reporting views, a stored procedure and a
-- trigger. It is safe to run again on the same database.
--
-- Run after schema.sql:
--   mysql -u root moraa_university < database/constraints.sql

USE moraa_university;

-- ---------------------------------------------------------------------------
-- View: student performance with credit-weighted GPA.
-- Grade points: A 4.0, A- 3.75, B+ 3.5, B 3.0, B- 2.75,
--               C+ 2.5, C 2.0, C- 1.75, D 1.0, F 0.0
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_StudentPerformance AS
SELECT
  s.StudentID,
  CONCAT(s.FirstName, ' ', s.LastName) AS StudentName,
  s.Email,
  d.DeptName,
  COUNT(DISTINCT e.EnrollID) AS CoursesEnrolled,
  COUNT(DISTINCT g.GradeID)  AS CoursesGraded,
  COALESCE(SUM(
    CASE WHEN g.GradeValue IN ('A','A-','B+','B','B-','C+','C','C-','D','F')
         THEN c.CreditHours END
  ), 0) AS GradedCredits,
  ROUND(
    COALESCE(SUM(
      CASE g.GradeValue
        WHEN 'A'  THEN 4.00 WHEN 'A-' THEN 3.75
        WHEN 'B+' THEN 3.50 WHEN 'B'  THEN 3.00 WHEN 'B-' THEN 2.75
        WHEN 'C+' THEN 2.50 WHEN 'C'  THEN 2.00 WHEN 'C-' THEN 1.75
        WHEN 'D'  THEN 1.00 WHEN 'F'  THEN 0.00
      END * c.CreditHours
    ), 0) / NULLIF(SUM(
      CASE WHEN g.GradeValue IN ('A','A-','B+','B','B-','C+','C','C-','D','F')
           THEN c.CreditHours END
    ), 0),
    2
  ) AS GPA
FROM Student s
JOIN Department d ON d.DeptID = s.DeptID
LEFT JOIN Enrollment e ON e.StudentID = s.StudentID
LEFT JOIN Course c ON c.CourseID = e.CourseID
LEFT JOIN Grade g ON g.EnrollID = e.EnrollID
GROUP BY s.StudentID, s.FirstName, s.LastName, s.Email, d.DeptName;

-- ---------------------------------------------------------------------------
-- View: course enrollment list with student names and grades.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_CourseEnrollment AS
SELECT
  c.CourseID,
  c.CourseName,
  c.CreditHours,
  d.DeptName,
  e.EnrollID,
  e.Semester,
  e.`Year`,
  s.StudentID,
  CONCAT(s.FirstName, ' ', s.LastName) AS StudentName,
  g.GradeValue
FROM Course c
JOIN Department d ON d.DeptID = c.DeptID
LEFT JOIN Enrollment e ON e.CourseID = c.CourseID
LEFT JOIN Student s ON s.StudentID = e.StudentID
LEFT JOIN Grade g ON g.EnrollID = e.EnrollID;

-- ---------------------------------------------------------------------------
-- View: department summary used by the dashboard.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_DepartmentSummary AS
SELECT
  d.DeptID,
  d.DeptName,
  (SELECT COUNT(*) FROM Student s WHERE s.DeptID = d.DeptID)     AS StudentCount,
  (SELECT COUNT(*) FROM Instructor i WHERE i.DeptID = d.DeptID)  AS InstructorCount,
  (SELECT COUNT(*) FROM Course c WHERE c.DeptID = d.DeptID)      AS CourseCount
FROM Department d;

-- ---------------------------------------------------------------------------
-- Stored procedure: GPA for one student. Returns one row, or no row if the
-- student does not exist. Single-statement body, so no DELIMITER is needed.
-- ---------------------------------------------------------------------------
DROP PROCEDURE IF EXISTS sp_StudentGPA;
CREATE PROCEDURE sp_StudentGPA (IN p_StudentID INT)
SELECT StudentID, StudentName, DeptName, CoursesEnrolled, CoursesGraded,
       GradedCredits, GPA
FROM vw_StudentPerformance
WHERE StudentID = p_StudentID;

-- ---------------------------------------------------------------------------
-- Trigger: normalize grade text before INSERT and UPDATE. The CHECK constraint
-- rejects any value outside the allowed set; the trigger removes case and
-- whitespace differences first (for example 'b+ ' becomes 'B+').
-- ---------------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_grade_before_insert;
CREATE TRIGGER trg_grade_before_insert
BEFORE INSERT ON Grade
FOR EACH ROW
SET NEW.GradeValue = UPPER(TRIM(NEW.GradeValue));

DROP TRIGGER IF EXISTS trg_grade_before_update;
CREATE TRIGGER trg_grade_before_update
BEFORE UPDATE ON Grade
FOR EACH ROW
SET NEW.GradeValue = UPPER(TRIM(NEW.GradeValue));
