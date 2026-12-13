// Grade CRUD with allowed grade values and enrollment check.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isPositiveInt, parseId } = require('../utils/validators');

// Allowed grade values for the GradeValue column (VARCHAR(2)).
const ALLOWED_GRADES = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'C-', 'D', 'F'];

function validate(body) {
  if (!isPositiveInt(body.EnrollID)) return 'EnrollID is required and must be a positive integer.';
  if (!body.GradeValue) return 'GradeValue is required.';
  if (!ALLOWED_GRADES.includes(String(body.GradeValue).trim())) {
    return `GradeValue must be one of: ${ALLOWED_GRADES.join(', ')}.`;
  }
  return null;
}

async function enrollmentExists(id) {
  const [rows] = await pool.execute('SELECT EnrollID FROM Enrollment WHERE EnrollID = ?', [id]);
  return rows.length > 0;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT g.GradeID, g.EnrollID, g.GradeValue, e.StudentID, e.CourseID, c.CourseName FROM Grade g JOIN Enrollment e ON e.EnrollID = g.EnrollID JOIN Course c ON c.CourseID = e.CourseID ORDER BY g.GradeID'
  );
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid grade id.' });
  const [rows] = await pool.execute(
    'SELECT g.GradeID, g.EnrollID, g.GradeValue, e.StudentID, e.CourseID, c.CourseName FROM Grade g JOIN Enrollment e ON e.EnrollID = g.EnrollID JOIN Course c ON c.CourseID = e.CourseID WHERE g.GradeID = ?',
    [id]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Grade not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { EnrollID } = req.body;
  const GradeValue = String(req.body.GradeValue).trim();
  if (!(await enrollmentExists(EnrollID))) return res.status(400).json({ error: 'Enrollment does not exist.' });
  const [result] = await pool.execute('INSERT INTO Grade (EnrollID, GradeValue) VALUES (?, ?)', [EnrollID, GradeValue]);
  res.status(201).json({ GradeID: result.insertId, EnrollID, GradeValue });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid grade id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { EnrollID } = req.body;
  const GradeValue = String(req.body.GradeValue).trim();
  if (!(await enrollmentExists(EnrollID))) return res.status(400).json({ error: 'Enrollment does not exist.' });
  const [result] = await pool.execute('UPDATE Grade SET EnrollID = ?, GradeValue = ? WHERE GradeID = ?', [
    EnrollID,
    GradeValue,
    id
  ]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Grade not found.' });
  res.json({ GradeID: id, EnrollID, GradeValue });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid grade id.' });
  const [result] = await pool.execute('DELETE FROM Grade WHERE GradeID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Grade not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove, ALLOWED_GRADES };
