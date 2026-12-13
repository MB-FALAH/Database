// API tests. They use an in-memory fake pool, so no MySQL server is needed.
const test = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createFakePool } = require('./fakeDb');

// Replace the real pool before the app loads its controllers.
const dbPath = require.resolve('../db');
require.cache[dbPath] = { id: dbPath, filename: dbPath, loaded: true, exports: { pool: createFakePool() } };

const app = require('../app');

let server;
let base;

test.before(async () => {
  server = app.listen(0, '127.0.0.1');
  await once(server, 'listening');
  base = `http://127.0.0.1:${server.address().port}`;
});

test.after(() => {
  server.close();
});

async function api(method, path, body) {
  const options = { method, headers: { 'Content-Type': 'application/json' } };
  if (body !== undefined) options.body = JSON.stringify(body);
  const res = await fetch(base + path, options);
  const text = await res.text();
  return { status: res.status, body: text ? JSON.parse(text) : null };
}

test('GET /api/health returns ok', async () => {
  const res = await api('GET', '/api/health');
  assert.equal(res.status, 200);
  assert.equal(res.body.status, 'ok');
});

test('unknown route returns 404 JSON', async () => {
  const res = await api('GET', '/api/unknown');
  assert.equal(res.status, 404);
  assert.ok(res.body.error);
});

test('departments: full CRUD cycle', async () => {
  const list = await api('GET', '/api/departments');
  assert.equal(list.status, 200);
  assert.ok(list.body.length >= 2);

  const created = await api('POST', '/api/departments', { DeptName: 'Law' });
  assert.equal(created.status, 201);
  const id = created.body.DeptID;
  assert.ok(id);

  const got = await api('GET', `/api/departments/${id}`);
  assert.equal(got.status, 200);
  assert.equal(got.body.DeptName, 'Law');

  const updated = await api('PUT', `/api/departments/${id}`, { DeptName: 'Law and Politics' });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.DeptName, 'Law and Politics');

  assert.equal((await api('DELETE', `/api/departments/${id}`)).status, 204);
  assert.equal((await api('GET', `/api/departments/${id}`)).status, 404);
});

test('departments: missing name returns 400', async () => {
  const res = await api('POST', '/api/departments', {});
  assert.equal(res.status, 400);
  assert.ok(res.body.error);
});

test('students: validation errors', async () => {
  const badEmail = await api('POST', '/api/students', {
    FirstName: 'A', LastName: 'B', Email: 'not-an-email', DeptID: 1
  });
  assert.equal(badEmail.status, 400);

  const badDept = await api('POST', '/api/students', {
    FirstName: 'A', LastName: 'B', Email: 'a@moraa.edu.af', DeptID: 999
  });
  assert.equal(badDept.status, 400);
});

test('students: full CRUD cycle', async () => {
  const created = await api('POST', '/api/students', {
    FirstName: 'Fatima', LastName: 'Noori', Email: 'fatima.noori@moraa.edu.af', Phone: '0700111222', DeptID: 1
  });
  assert.equal(created.status, 201);
  const id = created.body.StudentID;

  const list = await api('GET', '/api/students');
  assert.equal(list.status, 200);
  assert.ok(list.body.some((s) => s.StudentID === id));

  const updated = await api('PUT', `/api/students/${id}`, {
    FirstName: 'Fatima', LastName: 'Noori', Email: 'fatima.noori@moraa.edu.af', Phone: '0700999888', DeptID: 2
  });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.DeptID, 2);

  assert.equal((await api('DELETE', `/api/students/${id}`)).status, 204);
  assert.equal((await api('GET', `/api/students/${id}`)).status, 404);
});

test('instructors: CRUD and email validation', async () => {
  const bad = await api('POST', '/api/instructors', { Name: 'Dr. X', Email: 'bad', DeptID: 1 });
  assert.equal(bad.status, 400);

  const created = await api('POST', '/api/instructors', { Name: 'Dr. Zahra', Email: 'zahra.karimi@moraa.edu.af', DeptID: 1 });
  assert.equal(created.status, 201);
  const id = created.body.InstructorID;

  const updated = await api('PUT', `/api/instructors/${id}`, { Name: 'Dr. Zahra A.', Email: 'zahra.karimi@moraa.edu.af', DeptID: 2 });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.Name, 'Dr. Zahra A.');

  assert.equal((await api('DELETE', `/api/instructors/${id}`)).status, 204);
  assert.equal((await api('GET', `/api/instructors/${id}`)).status, 404);
});

test('courses: CRUD and credit hour validation', async () => {
  const bad = await api('POST', '/api/courses', { CourseName: 'Bad', CreditHours: 0, DeptID: 1 });
  assert.equal(bad.status, 400);

  const created = await api('POST', '/api/courses', { CourseName: 'Networks', CreditHours: 4, DeptID: 1 });
  assert.equal(created.status, 201);
  const id = created.body.CourseID;

  const got = await api('GET', `/api/courses/${id}`);
  assert.equal(got.status, 200);
  assert.equal(got.body.CreditHours, 4);

  const updated = await api('PUT', `/api/courses/${id}`, { CourseName: 'Networks II', CreditHours: 3, DeptID: 1 });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.CourseName, 'Networks II');

  assert.equal((await api('DELETE', `/api/courses/${id}`)).status, 204);
});

test('enrollments: foreign key check and CRUD', async () => {
  const bad = await api('POST', '/api/enrollments', { StudentID: 999, CourseID: 1, Semester: 'Fall', Year: 2026 });
  assert.equal(bad.status, 400);

  const created = await api('POST', '/api/enrollments', { StudentID: 2, CourseID: 2, Semester: 'Fall', Year: 2026 });
  assert.equal(created.status, 201);
  const id = created.body.EnrollID;

  const got = await api('GET', `/api/enrollments/${id}`);
  assert.equal(got.status, 200);
  assert.equal(got.body.CourseName, 'Marketing');

  const updated = await api('PUT', `/api/enrollments/${id}`, { StudentID: 2, CourseID: 2, Semester: 'Spring', Year: 2027 });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.Semester, 'Spring');

  assert.equal((await api('DELETE', `/api/enrollments/${id}`)).status, 204);
});

test('grades: allowed value check, CRUD and duplicate guard', async () => {
  const enrollment = await api('POST', '/api/enrollments', { StudentID: 2, CourseID: 1, Semester: 'Fall', Year: 2026 });
  const enrollId = enrollment.body.EnrollID;

  const bad = await api('POST', '/api/grades', { EnrollID: enrollId, GradeValue: 'Z' });
  assert.equal(bad.status, 400);

  const created = await api('POST', '/api/grades', { EnrollID: enrollId, GradeValue: 'B+' });
  assert.equal(created.status, 201);
  const id = created.body.GradeID;

  const duplicate = await api('POST', '/api/grades', { EnrollID: enrollId, GradeValue: 'A' });
  assert.equal(duplicate.status, 400);

  const updated = await api('PUT', `/api/grades/${id}`, { EnrollID: enrollId, GradeValue: 'A' });
  assert.equal(updated.status, 200);
  assert.equal(updated.body.GradeValue, 'A');

  assert.equal((await api('DELETE', `/api/grades/${id}`)).status, 204);
  assert.equal((await api('GET', `/api/grades/${id}`)).status, 404);
});

test('report: student performance', async () => {
  const missing = await api('GET', '/api/reports/student-performance/9999');
  assert.equal(missing.status, 404);

  const invalid = await api('GET', '/api/reports/student-performance/abc');
  assert.equal(invalid.status, 400);

  const enrollment = await api('POST', '/api/enrollments', { StudentID: 1, CourseID: 2, Semester: 'Fall', Year: 2026 });
  await api('POST', '/api/grades', { EnrollID: enrollment.body.EnrollID, GradeValue: 'B+' });

  const res = await api('GET', '/api/reports/student-performance/1');
  assert.equal(res.status, 200);
  assert.equal(res.body.student.StudentID, 1);
  assert.equal(res.body.summary.gpa, 3.5);
  assert.ok(res.body.enrollments.length >= 1);
});

test('report: course enrollment', async () => {
  const res = await api('GET', '/api/reports/course-enrollment/1');
  assert.equal(res.status, 200);
  assert.equal(res.body.course.CourseID, 1);
  assert.ok(res.body.enrollmentCount >= 1);

  assert.equal((await api('GET', '/api/reports/course-enrollment/9999')).status, 404);
});

test('report: department summary', async () => {
  const res = await api('GET', '/api/reports/department-summary');
  assert.equal(res.status, 200);
  const cs = res.body.find((d) => d.DeptName === 'Computer Science');
  assert.ok(cs);
  assert.ok(cs.StudentCount >= 1);
  assert.ok(cs.CourseCount >= 1);
});
