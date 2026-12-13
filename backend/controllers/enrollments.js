// Enrollment CRUD with student and course foreign-key checks.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isText, isPositiveInt, parseId, text } = require('../utils/validators');

function validate(body) {
  if (!isPositiveInt(body.StudentID)) return 'StudentID is required and must be a positive integer.';
  if (!isPositiveInt(body.CourseID)) return 'CourseID is required and must be a positive integer.';
  if (!isText(body.Semester, 20)) return 'Semester is required (max 20 characters).';
  if (!isPositiveInt(body.Year)) return 'Year is required and must be a positive integer.';
  return null;
}

async function studentExists(id) {
  const [rows] = await pool.execute('SELECT StudentID FROM Student WHERE StudentID = ?', [id]);
  return rows.length > 0;
}

async function courseExists(id) {
  const [rows] = await pool.execute('SELECT CourseID FROM Course WHERE CourseID = ?', [id]);
  return rows.length > 0;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT e.EnrollID, e.StudentID, e.CourseID, e.Semester, e.Year, s.FirstName, s.LastName, c.CourseName FROM Enrollment e JOIN Student s ON s.StudentID = e.StudentID JOIN Course c ON c.CourseID = e.CourseID ORDER BY e.EnrollID'
  );
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid enrollment id.' });
  const [rows] = await pool.execute(
    'SELECT e.EnrollID, e.StudentID, e.CourseID, e.Semester, e.Year, s.FirstName, s.LastName, c.CourseName FROM Enrollment e JOIN Student s ON s.StudentID = e.StudentID JOIN Course c ON c.CourseID = e.CourseID WHERE e.EnrollID = ?',
    [id]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Enrollment not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { StudentID, CourseID, Semester, Year } = req.body;
  if (!(await studentExists(StudentID))) return res.status(400).json({ error: 'Student does not exist.' });
  if (!(await courseExists(CourseID))) return res.status(400).json({ error: 'Course does not exist.' });
  const [result] = await pool.execute(
    'INSERT INTO Enrollment (StudentID, CourseID, Semester, Year) VALUES (?, ?, ?, ?)',
    [StudentID, CourseID, text(Semester), Number(Year)]
  );
  res.status(201).json({
    EnrollID: result.insertId,
    StudentID,
    CourseID,
    Semester: text(Semester),
    Year: Number(Year)
  });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid enrollment id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { StudentID, CourseID, Semester, Year } = req.body;
  if (!(await studentExists(StudentID))) return res.status(400).json({ error: 'Student does not exist.' });
  if (!(await courseExists(CourseID))) return res.status(400).json({ error: 'Course does not exist.' });
  const [result] = await pool.execute(
    'UPDATE Enrollment SET StudentID = ?, CourseID = ?, Semester = ?, Year = ? WHERE EnrollID = ?',
    [StudentID, CourseID, text(Semester), Number(Year), id]
  );
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Enrollment not found.' });
  res.json({ EnrollID: id, StudentID, CourseID, Semester: text(Semester), Year: Number(Year) });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid enrollment id.' });
  const [result] = await pool.execute('DELETE FROM Enrollment WHERE EnrollID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Enrollment not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove };
