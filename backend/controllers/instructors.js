// Instructor CRUD with department foreign-key check.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isText, isEmail, isPositiveInt, parseId, text } = require('../utils/validators');

function validate(body) {
  if (!isText(body.Name)) return 'Name is required (max 100 characters).';
  if (!isEmail(body.Email)) return 'A valid Email is required.';
  if (!isPositiveInt(body.DeptID)) return 'DeptID is required and must be a positive integer.';
  return null;
}

async function departmentExists(deptId) {
  const [rows] = await pool.execute('SELECT DeptID FROM Department WHERE DeptID = ?', [deptId]);
  return rows.length > 0;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute(
    'SELECT i.InstructorID, i.Name, i.Email, i.DeptID, d.DeptName FROM Instructor i LEFT JOIN Department d ON d.DeptID = i.DeptID ORDER BY i.InstructorID'
  );
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid instructor id.' });
  const [rows] = await pool.execute(
    'SELECT i.InstructorID, i.Name, i.Email, i.DeptID, d.DeptName FROM Instructor i LEFT JOIN Department d ON d.DeptID = i.DeptID WHERE i.InstructorID = ?',
    [id]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Instructor not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { Name, Email, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute('INSERT INTO Instructor (Name, Email, DeptID) VALUES (?, ?, ?)', [
    text(Name),
    text(Email),
    DeptID
  ]);
  res.status(201).json({ InstructorID: result.insertId, Name: text(Name), Email: text(Email), DeptID });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid instructor id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const { Name, Email, DeptID } = req.body;
  if (!(await departmentExists(DeptID))) {
    return res.status(400).json({ error: 'Department does not exist.' });
  }
  const [result] = await pool.execute('UPDATE Instructor SET Name = ?, Email = ?, DeptID = ? WHERE InstructorID = ?', [
    text(Name),
    text(Email),
    DeptID,
    id
  ]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Instructor not found.' });
  res.json({ InstructorID: id, Name: text(Name), Email: text(Email), DeptID });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid instructor id.' });
  const [result] = await pool.execute('DELETE FROM Instructor WHERE InstructorID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Instructor not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove };
