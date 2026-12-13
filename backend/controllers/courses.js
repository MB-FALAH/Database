// Course CRUD with credit-hours and department checks.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isText, isPositiveInt, parseId, text } = require('../utils/validators');

function validate(body) {
  if (!isText(body.CourseName)) return 'CourseName is required (max 100 characters).';
  if (!isPositiveInt(body.CreditHours)) return 'CreditHours is required and must be greater than 0.';
  if (!isPositiveInt(body.DeptID)) return 'DeptID is required and must be a positive integer.';
  return null;
}

async function departmentExists(deptId) {
  const [rows] = await pool.execute('SELECT DeptID FROM Department WHERE DeptID = ?', [deptId]);
  return rows.length > 0;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT c.CourseID, c.CourseName, c.CreditHours, c.DeptID, d.DeptName FROM Course c JOIN Department d ON d.DeptID = c.DeptID ORDER BY c.CourseID'
  );
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid course id.' });
  const [rows] = await pool.execute(
    'SELECT c.CourseID, c.CourseName, c.CreditHours, c.DeptID, d.DeptName FROM Course c JOIN Department d ON d.DeptID = c.DeptID WHERE c.CourseID = ?',
    [id]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Course not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { CourseName, CreditHours, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute('INSERT INTO Course (CourseName, CreditHours, DeptID) VALUES (?, ?, ?)', [
    text(CourseName),
    Number(CreditHours),
    DeptID
  ]);
  res.status(201).json({ CourseID: result.insertId, CourseName: text(CourseName), CreditHours: Number(CreditHours), DeptID });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid course id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { CourseName, CreditHours, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute(
    'UPDATE Course SET CourseName = ?, CreditHours = ?, DeptID = ? WHERE CourseID = ?',
    [text(CourseName), Number(CreditHours), DeptID, id]
  );
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Course not found.' });
  res.json({ CourseID: id, CourseName: text(CourseName), CreditHours: Number(CreditHours), DeptID });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid course id.' });
  const [result] = await pool.execute('DELETE FROM Course WHERE CourseID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Course not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove };
