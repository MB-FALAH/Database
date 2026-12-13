// Read-only report queries used by the dashboard.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { parseId } = require('../utils/validators');

// Grade points used for the GPA calculation.
const GRADE_POINTS = {
  A: 4.0,
  'A-': 3.75,
  'B+': 3.5,
  B: 3.0,
  'B-': 2.75,
  'C+': 2.5,
  C: 2.0,
  'C-': 1.75,
  D: 1.0,
  F: 0.0
};

const studentPerformance = asyncHandler(async (req, res) => {
  const id = parseId(req.params.studentId);
  if (!id) return res.status(400).json({ error: 'Invalid student id.' });

  const [students] = await pool.execute(
    'SELECT StudentID, FirstName, LastName, Email FROM Student WHERE StudentID = ?',
    [id]
  );
  if (students.length === 0) return res.status(404).json({ error: 'Student not found.' });

  const [enrollments] = await pool.execute(
    'SELECT e.EnrollID, c.CourseID, c.CourseName, c.CreditHours, e.Semester, e.Year, g.GradeValue FROM Enrollment e JOIN Course c ON c.CourseID = e.CourseID LEFT JOIN Grade g ON g.EnrollID = e.EnrollID WHERE e.StudentID = ? ORDER BY e.Year, e.Semester',
    [id]
  );

  let points = 0;
  let gradedCredits = 0;
  for (const row of enrollments) {
    if (row.GradeValue && GRADE_POINTS[row.GradeValue] !== undefined) {
      points += GRADE_POINTS[row.GradeValue] * row.CreditHours;
      gradedCredits += row.CreditHours;
    }
  }
  const gpa = gradedCredits > 0 ? Number((points / gradedCredits).toFixed(2)) : null;

  res.json({
    student: students[0],
    summary: {
      courses: enrollments.length,
      gradedCourses: enrollments.filter((e) => e.GradeValue).length,
      gradedCredits,
      gpa
    },
    enrollments
  });
});

const courseEnrollment = asyncHandler(async (req, res) => {
  const id = parseId(req.params.courseId);
  if (!id) return res.status(400).json({ error: 'Invalid course id.' });

  const [courses] = await pool.execute('SELECT CourseID, CourseName, CreditHours FROM Course WHERE CourseID = ?', [id]);
  if (courses.length === 0) return res.status(404).json({ error: 'Course not found.' });

  const [students] = await pool.execute(
    "SELECT e.EnrollID, e.Semester, e.Year, s.StudentID, CONCAT(s.FirstName, ' ', s.LastName) AS StudentName, g.GradeValue FROM Enrollment e JOIN Student s ON s.StudentID = e.StudentID LEFT JOIN Grade g ON g.EnrollID = e.EnrollID WHERE e.CourseID = ? ORDER BY s.StudentID",
    [id]
  );

  res.json({ course: courses[0], enrollmentCount: students.length, students });
});

const departmentSummary = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT d.DeptID, d.DeptName, (SELECT COUNT(*) FROM Student s WHERE s.DeptID = d.DeptID) AS StudentCount, (SELECT COUNT(*) FROM Instructor i WHERE i.DeptID = d.DeptID) AS InstructorCount, (SELECT COUNT(*) FROM Course c WHERE c.DeptID = d.DeptID) AS CourseCount FROM Department d ORDER BY d.DeptID'
  );
  res.json(rows);
});

module.exports = { studentPerformance, courseEnrollment, departmentSummary };
