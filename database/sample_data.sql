-- Moraa University Database System - sample data
-- All person names are Afghan names. Grades use the allowed set only.
-- Fixed IDs keep the data repeatable and easy to grade.
-- Load after schema.sql and constraints.sql:
--   mysql -u root moraa_university < database/sample_data.sql

USE moraa_university;

-- ---------------------------------------------------------------------------
-- Departments (3)
-- ---------------------------------------------------------------------------
INSERT INTO Department (DeptID, DeptName) VALUES
  (1, 'Computer Science'),
  (2, 'Business Administration'),
  (3, 'Civil Engineering');

-- ---------------------------------------------------------------------------
-- Students (8)
-- ---------------------------------------------------------------------------
INSERT INTO Student (StudentID, FirstName, LastName, Email, Phone, DeptID) VALUES
  (1, 'Ahmad',      'Mahmoudi', 'ahmad@moraa.edu.af',      '0700100001', 1),
  (2, 'Ali',        'Rezaei',   'ali@moraa.edu.af',        '0700100002', 1),
  (3, 'Fatima',     'Noori',    'fatima@moraa.edu.af',     '0700100003', 2),
  (4, 'Omar',       'Ahmadi',   'omar@moraa.edu.af',       '0700100004', 2),
  (5, 'Zahra',      'Karimi',   'zahra@moraa.edu.af',      '0700100005', 3),
  (6, 'Hassan',     'Mohammadi','hassan@moraa.edu.af',     '0700100006', 3),
  (7, 'Mariam',     'Rahimi',   'mariam@moraa.edu.af',     '0700100007', 1),
  (8, 'Najibullah', 'Anwari',   'najibullah@moraa.edu.af', '0700100008', 2);

-- ---------------------------------------------------------------------------
-- Instructors (3)
-- ---------------------------------------------------------------------------
INSERT INTO Instructor (InstructorID, Name, Email, DeptID) VALUES
  (1, 'Dr. Khalil Ahmadzai', 'khalil.ahmadzai@moraa.edu.af', 1),
  (2, 'Dr. Sima Anwari',     'sima.anwari@moraa.edu.af',     2),
  (3, 'Dr. Qari Naeemi',     'qari.naeemi@moraa.edu.af',     3);

-- ---------------------------------------------------------------------------
-- Courses (4)
-- ---------------------------------------------------------------------------
INSERT INTO Course (CourseID, CourseName, CreditHours, DeptID) VALUES
  (1, 'Database Systems',        3, 1),
  (2, 'Marketing',               3, 2),
  (3, 'Computer Networks',       4, 1),
  (4, 'Structural Engineering',  4, 3);

-- ---------------------------------------------------------------------------
-- Enrollments (10) - Fall 2026
-- ---------------------------------------------------------------------------
INSERT INTO Enrollment (EnrollID, StudentID, CourseID, Semester, `Year`) VALUES
  (1,  1, 1, 'Fall', 2026),
  (2,  1, 3, 'Fall', 2026),
  (3,  2, 1, 'Fall', 2026),
  (4,  3, 2, 'Fall', 2026),
  (5,  4, 2, 'Fall', 2026),
  (6,  5, 4, 'Fall', 2026),
  (7,  6, 4, 'Fall', 2026),
  (8,  7, 1, 'Fall', 2026),
  (9,  8, 2, 'Fall', 2026),
  (10, 2, 3, 'Fall', 2026);

-- ---------------------------------------------------------------------------
-- Grades (10) - one grade per enrollment, allowed values only
-- ---------------------------------------------------------------------------
INSERT INTO Grade (GradeID, EnrollID, GradeValue) VALUES
  (1,  1,  'A'),
  (2,  2,  'B+'),
  (3,  3,  'A-'),
  (4,  4,  'B'),
  (5,  5,  'C+'),
  (6,  6,  'A'),
  (7,  7,  'B-'),
  (8,  8,  'A'),
  (9,  9,  'B+'),
  (10, 10, 'C');
