// Department CRUD.
const { pool } = require('../db');
const asyncHandler = require('../utils/asyncHandler');
const { isText, parseId, text } = require('../utils/validators');

function validate(body) {
  if (!isText(body.DeptName)) return 'DeptName is required (max 100 characters).';
  return null;
}

const list = asyncHandler(async (req, res) => {
  const [rows] = await pool.execute('SELECT DeptID, DeptName FROM Department ORDER BY DeptID');
  res.json(rows);
});

const getById = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid department id.' });
  const [rows] = await pool.execute('SELECT DeptID, DeptName FROM Department WHERE DeptID = ?', [id]);
  if (rows.length === 0) return res.status(404).json({ error: 'Department not found.' });
  res.json(rows[0]);
});

const create = asyncHandler(async (req, res) => {
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const deptName = text(req.body.DeptName);
  const [result] = await pool.execute('INSERT INTO Department (DeptName) VALUES (?)', [deptName]);
  res.status(201).json({ DeptID: result.insertId, DeptName: deptName });
});

const update = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid department id.' });
  const error = validate(req.body);
  if (error) return res.status(400).json({ error });
  const deptName = text(req.body.DeptName);
  const [result] = await pool.execute('UPDATE Department SET DeptName = ? WHERE DeptID = ?', [deptName, id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Department not found.' });
  res.json({ DeptID: id, DeptName: deptName });
});

const remove = asyncHandler(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(400).json({ error: 'Invalid department id.' });
  const [result] = await pool.execute('DELETE FROM Department WHERE DeptID = ?', [id]);
  if (result.affectedRows === 0) return res.status(404).json({ error: 'Department not found.' });
  res.status(204).end();
});

module.exports = { list, getById, create, update, remove };
