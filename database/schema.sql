-- Moraa University Database System - physical schema
-- MySQL 8 / MariaDB 10.4+ (XAMPP). Every table is InnoDB, utf8mb4.
-- Naming follows the Word specification: singular entity tables, PascalCase
-- keys. New database objects use snake_case (audit columns, indexes,
-- constraints, views, procedures and triggers).

CREATE DATABASE IF NOT EXISTS moraa_university
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE moraa_university;

-- ---------------------------------------------------------------------------
-- Department: owner of students, instructors and courses.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Department (
  DeptID     INT          NOT NULL AUTO_INCREMENT,
  DeptName   VARCHAR(100) NOT NULL,
  created_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (DeptID),
  UNIQUE KEY uq_department_name (DeptName)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Student: one row per registered student.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Student (
  StudentID  INT          NOT NULL AUTO_INCREMENT,
  FirstName  VARCHAR(50)  NOT NULL,
  LastName   VARCHAR(50)  NOT NULL,
  Email      VARCHAR(100) NOT NULL,
  Phone      VARCHAR(20)  NULL,
  DeptID     INT          NOT NULL,
  created_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (StudentID),
  UNIQUE KEY uq_student_email (Email),
  KEY idx_student_dept (DeptID),
  CONSTRAINT fk_student_department FOREIGN KEY (DeptID)
    REFERENCES Department (DeptID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT chk_student_email CHECK (Email LIKE '%@%.%')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Instructor: teaching staff, assigned to one department.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Instructor (
  InstructorID INT          NOT NULL AUTO_INCREMENT,
  Name         VARCHAR(100) NOT NULL,
  Email        VARCHAR(100) NOT NULL,
  DeptID       INT          NOT NULL,
  created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (InstructorID),
  UNIQUE KEY uq_instructor_email (Email),
  KEY idx_instructor_dept (DeptID),
  CONSTRAINT fk_instructor_department FOREIGN KEY (DeptID)
    REFERENCES Department (DeptID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT chk_instructor_email CHECK (Email LIKE '%@%.%')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Course: offered by one department. Credit hours must be positive.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Course (
  CourseID    INT          NOT NULL AUTO_INCREMENT,
  CourseName  VARCHAR(100) NOT NULL,
  CreditHours INT          NOT NULL,
  DeptID      INT          NOT NULL,
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (CourseID),
  KEY idx_course_dept (DeptID),
  CONSTRAINT fk_course_department FOREIGN KEY (DeptID)
    REFERENCES Department (DeptID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT chk_course_credits CHECK (CreditHours > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Enrollment: one student in one course for one semester and year.
-- A student cannot take the same course twice in the same term.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Enrollment (
  EnrollID   INT         NOT NULL AUTO_INCREMENT,
  StudentID  INT         NOT NULL,
  CourseID   INT         NOT NULL,
  Semester   VARCHAR(20) NOT NULL,
  `Year`     SMALLINT    NOT NULL,
  created_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (EnrollID),
  UNIQUE KEY uq_enrollment_term (StudentID, CourseID, Semester, `Year`),
  KEY idx_enrollment_student (StudentID),
  KEY idx_enrollment_course (CourseID),
  KEY idx_enrollment_term (Semester, `Year`),
  CONSTRAINT fk_enrollment_student FOREIGN KEY (StudentID)
    REFERENCES Student (StudentID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_enrollment_course FOREIGN KEY (CourseID)
    REFERENCES Course (CourseID)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT chk_enrollment_year CHECK (`Year` >= 2000 AND `Year` <= 2100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Grade: zero or one grade for each enrollment. The allowed set is enforced
-- by a CHECK constraint and by the API validator.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Grade (
  GradeID    INT         NOT NULL AUTO_INCREMENT,
  EnrollID   INT         NOT NULL,
  GradeValue VARCHAR(2)  NOT NULL,
  created_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (GradeID),
  UNIQUE KEY uq_grade_enrollment (EnrollID),
  KEY idx_grade_value (GradeValue),
  CONSTRAINT fk_grade_enrollment FOREIGN KEY (EnrollID)
    REFERENCES Enrollment (EnrollID)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT chk_grade_value CHECK (GradeValue IN ('A','A-','B+','B','B-','C+','C','C-','D','F'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
