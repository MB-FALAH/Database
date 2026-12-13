// In-memory stand-in for the mysql2 pool. It handles the exact queries the API uses,
// so tests run without a MySQL server.
function createFakePool() {
  const db = {
    Department: [
      { DeptID: 1, DeptName: 'Computer Science' },
      { DeptID: 2, DeptName: 'Business' }
    ],
    Student: [
      { StudentID: 1, FirstName: 'Ahmad', LastName: 'Mahmoudi', Email: 'ahmad@moraa.edu.af', Phone: '0700000001', DeptID: 1 },
      { StudentID: 2, FirstName: 'Ali', LastName: 'Rezaei', Email: 'ali@moraa.edu.af', Phone: '0700000002', DeptID: 2 }
    ],
    Instructor: [{ InstructorID: 1, Name: 'Dr. Sima Anwari', Email: 'sima.anwari@moraa.edu.af', DeptID: 1 }],
    Course: [
      { CourseID: 1, CourseName: 'Database Systems', CreditHours: 3, DeptID: 1 },
      { CourseID: 2, CourseName: 'Marketing', CreditHours: 3, DeptID: 2 }
    ],
    Enrollment: [{ EnrollID: 1, StudentID: 1, CourseID: 1, Semester: 'Fall', Year: 2026 }],
    Grade: []
  };
  const seq = { Department: 2, Student: 2, Instructor: 1, Course: 2, Enrollment: 1, Grade: 0 };
  const nextId = (table) => (seq[table] += 1);
  const dupError = () => Object.assign(new Error('Duplicate entry'), { code: 'ER_DUP_ENTRY' });

  const find = (table, key, id) => db[table].find((row) => Number(row[key]) === Number(id));
  const deptName = (deptId) => (find('Department', 'DeptID', deptId) || {}).DeptName || null;
  const result = (insertId) => [{ insertId, affectedRows: 1 }];

  const handlers = {
    Department: {
      selectAll: (q) => q === 'SELECT DeptID, DeptName FROM Department ORDER BY DeptID',
      selectOne: (q) => q === 'SELECT DeptID, DeptName FROM Department WHERE DeptID = ?'
    }
  };
  void handlers;

  async function execute(sql, params = []) {
    const q = String(sql).replace(/\s+/g, ' ').trim();
    const p = params;

    // ---------- existence checks ----------
    if (q === 'SELECT DeptID FROM Department WHERE DeptID = ?') {
      const row = find('Department', 'DeptID', p[0]);
      return [row ? [row] : []];
    }
    if (q === 'SELECT StudentID FROM Student WHERE StudentID = ?') {
      const row = find('Student', 'StudentID', p[0]);
      return [row ? [row] : []];
    }
    if (q === 'SELECT CourseID FROM Course WHERE CourseID = ?') {
      const row = find('Course', 'CourseID', p[0]);
      return [row ? [row] : []];
    }
    if (q === 'SELECT EnrollID FROM Enrollment WHERE EnrollID = ?') {
      const row = find('Enrollment', 'EnrollID', p[0]);
      return [row ? [row] : []];
    }

    // ---------- Department ----------
    if (q === 'SELECT DeptID, DeptName FROM Department ORDER BY DeptID') {
      return [db.Department.slice().sort((a, b) => a.DeptID - b.DeptID)];
    }
    if (q === 'SELECT DeptID, DeptName FROM Department WHERE DeptID = ?') {
      const row = find('Department', 'DeptID', p[0]);
      return [row ? [row] : []];
    }
    if (q === 'INSERT INTO Department (DeptName) VALUES (?)') {
      if (db.Department.some((d) => d.DeptName === p[0])) throw dupError();
      const row = { DeptID: nextId('Department'), DeptName: p[0] };
      db.Department.push(row);
      return result(row.DeptID);
    }
    if (q === 'UPDATE Department SET DeptName = ? WHERE DeptID = ?') {
      const row = find('Department', 'DeptID', p[1]);
      if (!row) return [{ affectedRows: 0 }];
      row.DeptName = p[0];
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Department WHERE DeptID = ?') {
      const i = db.Department.findIndex((d) => Number(d.DeptID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Department.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Student ----------
    if (q.startsWith('SELECT s.StudentID') && q.includes('WHERE s.StudentID = ?')) {
      const row = find('Student', 'StudentID', p[0]);
      return [row ? [{ ...row, DeptName: deptName(row.DeptID) }] : []];
    }
    if (q.startsWith('SELECT s.StudentID')) {
      return [db.Student.map((s) => ({ ...s, DeptName: deptName(s.DeptID) }))];
    }
    if (q === 'INSERT INTO Student (FirstName, LastName, Email, Phone, DeptID) VALUES (?, ?, ?, ?, ?)') {
      if (db.Student.some((s) => s.Email === p[2])) throw dupError();
      const row = {
        StudentID: nextId('Student'),
        FirstName: p[0],
        LastName: p[1],
        Email: p[2],
        Phone: p[3],
        DeptID: p[4]
      };
      db.Student.push(row);
      return result(row.StudentID);
    }
    if (q === 'UPDATE Student SET FirstName = ?, LastName = ?, Email = ?, Phone = ?, DeptID = ? WHERE StudentID = ?') {
      const row = find('Student', 'StudentID', p[5]);
      if (!row) return [{ affectedRows: 0 }];
      if (db.Student.some((s) => s.Email === p[2] && s.StudentID !== row.StudentID)) throw dupError();
      Object.assign(row, { FirstName: p[0], LastName: p[1], Email: p[2], Phone: p[3], DeptID: p[4] });
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Student WHERE StudentID = ?') {
      const i = db.Student.findIndex((s) => Number(s.StudentID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Student.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Instructor ----------
    if (q.startsWith('SELECT i.InstructorID') && q.includes('WHERE i.InstructorID = ?')) {
      const row = find('Instructor', 'InstructorID', p[0]);
      return [row ? [{ ...row, DeptName: deptName(row.DeptID) }] : []];
    }
    if (q.startsWith('SELECT i.InstructorID')) {
      return [db.Instructor.map((i) => ({ ...i, DeptName: deptName(i.DeptID) }))];
    }
    if (q === 'INSERT INTO Instructor (Name, Email, DeptID) VALUES (?, ?, ?)') {
      if (db.Instructor.some((i) => i.Email === p[1])) throw dupError();
      const row = { InstructorID: nextId('Instructor'), Name: p[0], Email: p[1], DeptID: p[2] };
      db.Instructor.push(row);
      return result(row.InstructorID);
    }
    if (q === 'UPDATE Instructor SET Name = ?, Email = ?, DeptID = ? WHERE InstructorID = ?') {
      const row = find('Instructor', 'InstructorID', p[3]);
      if (!row) return [{ affectedRows: 0 }];
      Object.assign(row, { Name: p[0], Email: p[1], DeptID: p[2] });
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Instructor WHERE InstructorID = ?') {
      const i = db.Instructor.findIndex((r) => Number(r.InstructorID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Instructor.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Course ----------
    if (q === 'SELECT CourseID, CourseName, CreditHours FROM Course WHERE CourseID = ?') {
      const row = find('Course', 'CourseID', p[0]);
      return [row ? [row] : []];
    }
    if (q.startsWith('SELECT c.CourseID') && q.includes('WHERE c.CourseID = ?')) {
      const row = find('Course', 'CourseID', p[0]);
      return [row ? [{ ...row, DeptName: deptName(row.DeptID) }] : []];
    }
    if (q.startsWith('SELECT c.CourseID')) {
      return [db.Course.map((c) => ({ ...c, DeptName: deptName(c.DeptID) }))];
    }
    if (q === 'INSERT INTO Course (CourseName, CreditHours, DeptID) VALUES (?, ?, ?)') {
      const row = { CourseID: nextId('Course'), CourseName: p[0], CreditHours: p[1], DeptID: p[2] };
      db.Course.push(row);
      return result(row.CourseID);
    }
    if (q === 'UPDATE Course SET CourseName = ?, CreditHours = ?, DeptID = ? WHERE CourseID = ?') {
      const row = find('Course', 'CourseID', p[3]);
      if (!row) return [{ affectedRows: 0 }];
      Object.assign(row, { CourseName: p[0], CreditHours: p[1], DeptID: p[2] });
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Course WHERE CourseID = ?') {
      const i = db.Course.findIndex((r) => Number(r.CourseID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Course.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Enrollment ----------
    if (q.startsWith('SELECT e.EnrollID') && q.includes('WHERE e.EnrollID = ?')) {
      const row = find('Enrollment', 'EnrollID', p[0]);
      if (!row) return [[]];
      const s = find('Student', 'StudentID', row.StudentID) || {};
      const c = find('Course', 'CourseID', row.CourseID) || {};
      return [[{ ...row, FirstName: s.FirstName, LastName: s.LastName, CourseName: c.CourseName }]];
    }
    if (q.startsWith('SELECT e.EnrollID') && !q.includes('LEFT JOIN Grade')) {
      return [
        db.Enrollment.map((e) => {
          const s = find('Student', 'StudentID', e.StudentID) || {};
          const c = find('Course', 'CourseID', e.CourseID) || {};
          return { ...e, FirstName: s.FirstName, LastName: s.LastName, CourseName: c.CourseName };
        })
      ];
    }
    if (q === 'INSERT INTO Enrollment (StudentID, CourseID, Semester, Year) VALUES (?, ?, ?, ?)') {
      const clash = db.Enrollment.some(
        (e) =>
          Number(e.StudentID) === Number(p[0]) &&
          Number(e.CourseID) === Number(p[1]) &&
          e.Semester === p[2] &&
          Number(e.Year) === Number(p[3])
      );
      if (clash) throw dupError();
      const row = { EnrollID: nextId('Enrollment'), StudentID: p[0], CourseID: p[1], Semester: p[2], Year: p[3] };
      db.Enrollment.push(row);
      return result(row.EnrollID);
    }
    if (q === 'UPDATE Enrollment SET StudentID = ?, CourseID = ?, Semester = ?, Year = ? WHERE EnrollID = ?') {
      const row = find('Enrollment', 'EnrollID', p[4]);
      if (!row) return [{ affectedRows: 0 }];
      Object.assign(row, { StudentID: p[0], CourseID: p[1], Semester: p[2], Year: p[3] });
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Enrollment WHERE EnrollID = ?') {
      const i = db.Enrollment.findIndex((r) => Number(r.EnrollID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Enrollment.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Grade ----------
    if (q.startsWith('SELECT g.GradeID') && q.includes('WHERE g.GradeID = ?')) {
      const row = find('Grade', 'GradeID', p[0]);
      if (!row) return [[]];
      const e = find('Enrollment', 'EnrollID', row.EnrollID) || {};
      const c = find('Course', 'CourseID', e.CourseID) || {};
      return [[{ ...row, StudentID: e.StudentID, CourseID: e.CourseID, CourseName: c.CourseName }]];
    }
    if (q.startsWith('SELECT g.GradeID')) {
      return [
        db.Grade.map((g) => {
          const e = find('Enrollment', 'EnrollID', g.EnrollID) || {};
          const c = find('Course', 'CourseID', e.CourseID) || {};
          return { ...g, StudentID: e.StudentID, CourseID: e.CourseID, CourseName: c.CourseName };
        })
      ];
    }
    if (q === 'INSERT INTO Grade (EnrollID, GradeValue) VALUES (?, ?)') {
      if (db.Grade.some((g) => Number(g.EnrollID) === Number(p[0]))) throw dupError();
      const row = { GradeID: nextId('Grade'), EnrollID: p[0], GradeValue: p[1] };
      db.Grade.push(row);
      return result(row.GradeID);
    }
    if (q === 'UPDATE Grade SET EnrollID = ?, GradeValue = ? WHERE GradeID = ?') {
      const row = find('Grade', 'GradeID', p[2]);
      if (!row) return [{ affectedRows: 0 }];
      Object.assign(row, { EnrollID: p[0], GradeValue: p[1] });
      return [{ affectedRows: 1 }];
    }
    if (q === 'DELETE FROM Grade WHERE GradeID = ?') {
      const i = db.Grade.findIndex((r) => Number(r.GradeID) === Number(p[0]));
      if (i === -1) return [{ affectedRows: 0 }];
      db.Grade.splice(i, 1);
      return [{ affectedRows: 1 }];
    }

    // ---------- Reports ----------
    if (q === 'SELECT StudentID, FirstName, LastName, Email FROM Student WHERE StudentID = ?') {
      const row = find('Student', 'StudentID', p[0]);
      if (!row) return [[]];
      return [[{ StudentID: row.StudentID, FirstName: row.FirstName, LastName: row.LastName, Email: row.Email }]];
    }
    if (q.includes('LEFT JOIN Grade g ON g.EnrollID = e.EnrollID WHERE e.StudentID = ?')) {
      const rows = db.Enrollment
        .filter((e) => Number(e.StudentID) === Number(p[0]))
        .map((e) => {
          const c = find('Course', 'CourseID', e.CourseID) || {};
          const g = db.Grade.find((x) => Number(x.EnrollID) === Number(e.EnrollID));
          return {
            EnrollID: e.EnrollID,
            CourseID: c.CourseID,
            CourseName: c.CourseName,
            CreditHours: c.CreditHours,
            Semester: e.Semester,
            Year: e.Year,
            GradeValue: g ? g.GradeValue : null
          };
        });
      return [rows];
    }
    if (q.includes('AS StudentName')) {
      const rows = db.Enrollment
        .filter((e) => Number(e.CourseID) === Number(p[0]))
        .map((e) => {
          const s = find('Student', 'StudentID', e.StudentID) || {};
          const g = db.Grade.find((x) => Number(x.EnrollID) === Number(e.EnrollID));
          return {
            EnrollID: e.EnrollID,
            Semester: e.Semester,
            Year: e.Year,
            StudentID: s.StudentID,
            StudentName: `${s.FirstName} ${s.LastName}`,
            GradeValue: g ? g.GradeValue : null
          };
        });
      return [rows];
    }
    if (q.includes('AS StudentCount')) {
      const rows = db.Department.map((d) => ({
        DeptID: d.DeptID,
        DeptName: d.DeptName,
        StudentCount: db.Student.filter((s) => Number(s.DeptID) === Number(d.DeptID)).length,
        InstructorCount: db.Instructor.filter((i) => Number(i.DeptID) === Number(d.DeptID)).length,
        CourseCount: db.Course.filter((c) => Number(c.DeptID) === Number(d.DeptID)).length
      }));
      return [rows];
    }

    throw new Error(`Fake DB: unhandled query: ${q}`);
  }

  return { execute };
}

module.exports = { createFakePool };
