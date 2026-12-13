// Student CRUD with department foreign-key check.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isText, isEmail, isPositiveInt, parseId, text } = require('../utils/validators');

function validate(body) {
  if (!isText(body.FirstName, 50)) return 'FirstName is required (max 50 characters).';
  if (!isText(body.LastName, 50)) return 'LastName is required (max 50 characters).';
  if (!isEmail(body.Email)) return 'A valid Email is required.';
  if (body.Phone != null && !isText(body.Phone, 20)) return 'Phone must be max 20 characters.';
  if (!isPositiveInt(body.DeptID)) return 'DeptID is required and must be a positive integer.';
  return null;
}

async function departmentExists(deptId) {
  const [rows] = await pool.execute('SELECT DeptID FROM Department WHERE DeptID = ?', [deptId]);
  return rows.length > 0;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT s.StudentID, s.FirstName, s.LastName, s.Email, s.Phone, s.DeptID, d.DeptName FROM Student s JOIN Department d ON d.DeptID = s.DeptID ORDER BY s.StudentID'
  );
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid student id.' });
  const [rows] = await pool.execute(
    'SELECT s.StudentID, s.FirstName, s.LastName, s.Email, s.Phone, s.DeptID, d.DeptName FROM Student s JOIN Department d ON d.DeptID = s.DeptID WHERE s.StudentID = ?',
    [id]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Student not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { FirstName, LastName, Email, Phone, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute(
    'INSERT INTO Student (FirstName, LastName, Email, Phone, DeptID) VALUES (?, ?, ?, ?, ?)',
    [text(FirstName), text(LastName), text(Email), text(Phone) || null, DeptID]
  );
  res.status(201).json({
    StudentID: result.insertId,
    FirstName: text(FirstName),
    LastName: text(LastName),
    Email: text(Email),
    Phone: text(Phone) || null,
    DeptID
  });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid student id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { FirstName, LastName, Email, Phone, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute(
    'UPDATE Student SET FirstName = ?, LastName = ?, Email = ?, Phone = ?, DeptID = ? WHERE StudentID = ?',
    [text(FirstName), text(LastName), text(Email), text(Phone) || null, DeptID, id]
  );
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Student not found.' });
  res.json({ StudentID: id, FirstName: text(FirstName), LastName: text(LastName), Email: text(Email), Phone: text(Phone) || null, DeptID });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid student id.' });
  const [result] = await pool.execute('DELETE FROM Student WHERE StudentID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Student not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove };
