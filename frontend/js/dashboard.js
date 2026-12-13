// Dashboard logic: tabs, forms, tables and reports.
const state = {
  departments: [],
  students: [],
  courses: [],
  enrollments: [],
  grades: []
};

const GRADE_VALUES = ['A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'C-', 'D', 'F'];

/* ---------- Small helpers ---------- */
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

function escapeHtml(value) {
  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function showAlert(message, type = 'error') {
  const box = $('#alert');
  box.textContent = message;
  box.className = `alert ${type} show`;
  clearTimeout(showAlert.timer);
  showAlert.timer = setTimeout(() => {
    box.className = 'alert';
  }, 6000);
}

function gradeBadge(value) {
  if (!value) return '<span class="grade-badge none">-</span>';
  const cls = value === 'F' ? 'grade-badge fail' : 'grade-badge';
  return `<span class="${cls}">${escapeHtml(value)}</span>`;
}

function setLoading(container, message = 'Loading...') {
  container.innerHTML = `<div class="loading"><span class="spinner"></span>${escapeHtml(message)}</div>`;
}

function setError(container, error) {
  container.innerHTML = `<div class="empty">Could not load data: ${escapeHtml(error.message)}</div>`;
}

/* ---------- Tabs ---------- */
function initTabs() {
  $$('.tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      $$('.tab').forEach((t) => t.classList.remove('active'));
      $$('.panel').forEach((p) => p.classList.remove('active'));
      tab.classList.add('active');
      const panel = document.getElementById(tab.dataset.panel);
      if (panel) panel.classList.add('active');
    });
  });
}

/* ---------- Data loading ---------- */
async function loadAll() {
  const [departments, students, courses, enrollments, grades] = await Promise.all([
    api.list('departments'),
    api.list('students'),
    api.list('courses'),
    api.list('enrollments'),
    api.list('grades')
  ]);
  Object.assign(state, { departments, students, courses, enrollments, grades });
  renderStudentTable();
  renderCourseTable();
  renderEnrollmentTable();
  renderGradeTable();
  fillSelects();
}

async function refresh() {
  try {
    await loadAll();
  } catch (error) {
    showAlert(`Could not refresh data: ${error.message}`);
  }
}

/* ---------- Selects and form lists ---------- */
function optionList(items, valueKey, labelFn, placeholder) {
  const parts = [`<option value="">${escapeHtml(placeholder)}</option>`];
  items.forEach((item) => {
    parts.push(`<option value="${item[valueKey]}">${escapeHtml(labelFn(item))}</option>`);
  });
  return parts.join('');
}

function fillSelects() {
  $('#studentDept').innerHTML = optionList(state.departments, 'DeptID', (d) => d.DeptName, 'Select a department');

  $('#enrollStudent').innerHTML = optionList(
    state.students,
    'StudentID',
    (s) => `${s.FirstName} ${s.LastName} (${s.StudentID})`,
    'Select a student'
  );
  $('#enrollCourse').innerHTML = optionList(state.courses, 'CourseID', (c) => `${c.CourseName} (${c.CourseID})`, 'Select a course');

  const gradeOptions = GRADE_VALUES.map((g) => `<option value="${g}">${g}</option>`).join('');
  $('#gradeValue').innerHTML = `<option value="">Select a grade</option>${gradeOptions}`;

  $('#gradeEnrollment').innerHTML = optionList(
    state.enrollments,
    'EnrollID',
    (e) => {
      const graded = state.grades.some((g) => Number(g.EnrollID) === Number(e.EnrollID));
      const suffix = graded ? ' - already graded' : '';
      return `${e.FirstName} ${e.LastName} / ${e.CourseName} - ${e.Semester} ${e.Year} (${e.EnrollID})${suffix}`;
    },
    'Select an enrollment'
  );

  $('#reportStudent').innerHTML = optionList(
    state.students,
    'StudentID',
    (s) => `${s.FirstName} ${s.LastName} (${s.StudentID})`,
    'Select a student'
  );
  $('#reportCourse').innerHTML = optionList(
    state.courses,
    'CourseID',
    (c) => `${c.CourseName} (${c.CourseID})`,
    'Select a course'
  );
}

/* ---------- Tables ---------- */
function renderStudentTable() {
  const box = $('#studentsTable');
  if (state.students.length === 0) {
    box.innerHTML = '<div class="empty">No students yet. Add the first one with the form.</div>';
    return;
  }
  box.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Department</th><th></th></tr></thead>
        <tbody>
          ${state.students
            .map(
              (s) => `<tr>
                <td>${s.StudentID}</td>
                <td>${escapeHtml(s.FirstName)} ${escapeHtml(s.LastName)}</td>
                <td>${escapeHtml(s.Email)}</td>
                <td>${escapeHtml(s.Phone || '-')}</td>
                <td>${escapeHtml(s.DeptName || s.DeptID)}</td>
                <td><button class="btn btn-danger btn-sm" data-delete-student="${s.StudentID}">Delete</button></td>
              </tr>`
            )
            .join('')}
        </tbody>
      </table>
    </div>`;
  box.querySelectorAll('[data-delete-student]').forEach((btn) => {
    btn.addEventListener('click', () => deleteStudent(btn.dataset.deleteStudent, btn));
  });
}

function renderCourseTable() {
  const box = $('#coursesTable');
  if (state.courses.length === 0) {
    box.innerHTML = '<div class="empty">No courses yet.</div>';
    return;
  }
  box.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Course</th><th>Credit hours</th><th>Department</th><th>Enrolled</th></tr></thead>
        <tbody>
          ${state.courses
            .map((c) => {
              const count = state.enrollments.filter((e) => Number(e.CourseID) === Number(c.CourseID)).length;
              return `<tr>
                <td>${c.CourseID}</td>
                <td>${escapeHtml(c.CourseName)}</td>
                <td>${c.CreditHours}</td>
                <td>${escapeHtml(c.DeptName || c.DeptID)}</td>
                <td>${count}</td>
              </tr>`;
            })
            .join('')}
        </tbody>
      </table>
    </div>`;
}

function renderEnrollmentTable() {
  const box = $('#enrollmentsTable');
  if (state.enrollments.length === 0) {
    box.innerHTML = '<div class="empty">No enrollments yet.</div>';
    return;
  }
  box.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Student</th><th>Course</th><th>Semester</th><th>Year</th><th></th></tr></thead>
        <tbody>
          ${state.enrollments
            .map(
              (e) => `<tr>
                <td>${e.EnrollID}</td>
                <td>${escapeHtml(e.FirstName)} ${escapeHtml(e.LastName)}</td>
                <td>${escapeHtml(e.CourseName)}</td>
                <td>${escapeHtml(e.Semester)}</td>
                <td>${e.Year}</td>
                <td><button class="btn btn-danger btn-sm" data-delete-enrollment="${e.EnrollID}">Delete</button></td>
              </tr>`
            )
            .join('')}
        </tbody>
      </table>
    </div>`;
  box.querySelectorAll('[data-delete-enrollment]').forEach((btn) => {
    btn.addEventListener('click', () => deleteEntity('enrollments', btn.dataset.deleteEnrollment, btn));
  });
}

function renderGradeTable() {
  const box = $('#gradesTable');
  if (state.grades.length === 0) {
    box.innerHTML = '<div class="empty">No grades yet. Pick an enrollment and enter a grade.</div>';
    return;
  }
  box.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead><tr><th>Student</th><th>Course</th><th>Grade</th><th></th></tr></thead>
        <tbody>
          ${state.grades
            .map((g) => {
              const student = state.students.find((s) => Number(s.StudentID) === Number(g.StudentID));
              const name = student ? `${student.FirstName} ${student.LastName}` : `Student ${g.StudentID}`;
              return `<tr>
                <td>${escapeHtml(name)}</td>
                <td>${escapeHtml(g.CourseName || g.CourseID)}</td>
                <td>${gradeBadge(g.GradeValue)}</td>
                <td><button class="btn btn-danger btn-sm" data-delete-grade="${g.GradeID}">Delete</button></td>
              </tr>`;
            })
            .join('')}
        </tbody>
      </table>
    </div>`;
  box.querySelectorAll('[data-delete-grade]').forEach((btn) => {
    btn.addEventListener('click', () => deleteEntity('grades', btn.dataset.deleteGrade, btn));
  });
}

/* ---------- Mutations ---------- */
async function deleteEntity(entity, id, button) {
  if (!window.confirm('Delete this record? This cannot be undone.')) return;
  button.disabled = true;
  try {
    await api.remove(entity, id);
    showAlert('Record deleted.', 'ok');
    await refresh();
    if (entity === 'enrollments') await runStudentReport();
  } catch (error) {
    button.disabled = false;
    showAlert(error.message);
  }
}

function deleteStudent(id, button) {
  return deleteEntity('students', id, button);
}

async function handleStudentSubmit(event) {
  event.preventDefault();
  const button = $('#studentSubmit');
  button.disabled = true;
  try {
    await api.create('students', {
      FirstName: $('#studentFirstName').value.trim(),
      LastName: $('#studentLastName').value.trim(),
      Email: $('#studentEmail').value.trim(),
      Phone: $('#studentPhone').value.trim() || null,
      DeptID: Number($('#studentDept').value)
    });
    event.target.reset();
    showAlert('Student saved.', 'ok');
    await refresh();
  } catch (error) {
    showAlert(error.message);
  } finally {
    button.disabled = false;
  }
}

async function handleCourseSubmit(event) {
  event.preventDefault();
  const button = $('#courseSubmit');
  button.disabled = true;
  try {
    await api.create('courses', {
      CourseName: $('#courseName').value.trim(),
      CreditHours: Number($('#courseCredits').value),
      DeptID: Number($('#courseDept').value)
    });
    event.target.reset();
    showAlert('Course saved.', 'ok');
    await refresh();
  } catch (error) {
    showAlert(error.message);
  } finally {
    button.disabled = false;
  }
}

async function handleEnrollSubmit(event) {
  event.preventDefault();
  const button = $('#enrollSubmit');
  button.disabled = true;
  try {
    await api.create('enrollments', {
      StudentID: Number($('#enrollStudent').value),
      CourseID: Number($('#enrollCourse').value),
      Semester: $('#enrollSemester').value.trim(),
      Year: Number($('#enrollYear').value)
    });
    showAlert('Enrollment saved.', 'ok');
    await refresh();
  } catch (error) {
    showAlert(error.message);
  } finally {
    button.disabled = false;
  }
}

async function handleGradeSubmit(event) {
  event.preventDefault();
  const button = $('#gradeSubmit');
  button.disabled = true;
  try {
    await api.create('grades', {
      EnrollID: Number($('#gradeEnrollment').value),
      GradeValue: $('#gradeValue').value
    });
    showAlert('Grade saved.', 'ok');
    await refresh();
    await runStudentReport();
  } catch (error) {
    showAlert(error.message);
  } finally {
    button.disabled = false;
  }
}

/* ---------- Reports ---------- */
async function runStudentReport() {
  const box = $('#studentReport');
  const studentId = $('#reportStudent').value;
  if (!studentId) {
    box.innerHTML = '<div class="empty">Select a student to see the report.</div>';
    return;
  }
  setLoading(box, 'Loading report...');
  try {
    const data = await api.reports.studentPerformance(studentId);
    const name = `${data.student.FirstName} ${data.student.LastName}`;
    const rows = data.enrollments
      .map(
        (e) => `<tr>
          <td>${escapeHtml(e.CourseName)}</td>
          <td>${e.CreditHours}</td>
          <td>${escapeHtml(e.Semester)}</td>
          <td>${e.Year}</td>
          <td>${gradeBadge(e.GradeValue)}</td>
        </tr>`
      )
      .join('');
    box.innerHTML = `
      <div class="summary-grid">
        <div class="summary-tile"><span>Student</span><strong style="font-size:1rem">${escapeHtml(name)}</strong></div>
        <div class="summary-tile"><span>Courses</span><strong>${data.summary.courses}</strong></div>
        <div class="summary-tile"><span>Graded credits</span><strong>${data.summary.gradedCredits}</strong></div>
        <div class="summary-tile"><span>GPA</span><strong>${data.summary.gpa == null ? '-' : data.summary.gpa}</strong></div>
      </div>
      ${rows
        ? `<div class="table-wrap"><table>
            <thead><tr><th>Course</th><th>Credits</th><th>Semester</th><th>Year</th><th>Grade</th></tr></thead>
            <tbody>${rows}</tbody>
          </table></div>`
        : '<div class="empty">This student has no enrollments yet.</div>'}
    `;
  } catch (error) {
    setError(box, error);
  }
}

async function runCourseReport() {
  const box = $('#courseReport');
  const courseId = $('#reportCourse').value;
  if (!courseId) {
    box.innerHTML = '<div class="empty">Select a course to see the report.</div>';
    return;
  }
  setLoading(box, 'Loading report...');
  try {
    const data = await api.reports.courseEnrollment(courseId);
    const rows = data.students
      .map(
        (s) => `<tr>
          <td>${s.StudentID}</td>
          <td>${escapeHtml(s.StudentName)}</td>
          <td>${escapeHtml(s.Semester)}</td>
          <td>${s.Year}</td>
          <td>${gradeBadge(s.GradeValue)}</td>
        </tr>`
      )
      .join('');
    box.innerHTML = `
      <div class="summary-grid">
        <div class="summary-tile"><span>Course</span><strong style="font-size:1rem">${escapeHtml(data.course.CourseName)}</strong></div>
        <div class="summary-tile"><span>Credit hours</span><strong>${data.course.CreditHours}</strong></div>
        <div class="summary-tile"><span>Enrolled students</span><strong>${data.enrollmentCount}</strong></div>
        <div class="summary-tile"><span>Course ID</span><strong>${data.course.CourseID}</strong></div>
      </div>
      ${rows
        ? `<div class="table-wrap"><table>
            <thead><tr><th>ID</th><th>Student</th><th>Semester</th><th>Year</th><th>Grade</th></tr></thead>
            <tbody>${rows}</tbody>
          </table></div>`
        : '<div class="empty">No students are enrolled in this course.</div>'}
    `;
  } catch (error) {
    setError(box, error);
  }
}

async function runDepartmentReport() {
  const box = $('#departmentReport');
  setLoading(box, 'Loading report...');
  try {
    const rows = await api.reports.departmentSummary();
    if (rows.length === 0) {
      box.innerHTML = '<div class="empty">No departments yet.</div>';
      return;
    }
    box.innerHTML = `
      <div class="table-wrap"><table>
        <thead><tr><th>ID</th><th>Department</th><th>Students</th><th>Instructors</th><th>Courses</th></tr></thead>
        <tbody>
          ${rows
            .map(
              (d) => `<tr>
                <td>${d.DeptID}</td>
                <td>${escapeHtml(d.DeptName)}</td>
                <td>${d.StudentCount}</td>
                <td>${d.InstructorCount}</td>
                <td>${d.CourseCount}</td>
              </tr>`
            )
            .join('')}
        </tbody>
      </table></div>`;
  } catch (error) {
    setError(box, error);
  }
}

/* ---------- Health and start ---------- */
async function checkHealth() {
  const pill = $('#healthPill');
  const text = $('#healthText');
  try {
    await api.health();
    text.textContent = 'API online';
    pill.classList.remove('bad');
  } catch (error) {
    text.textContent = 'API offline';
    pill.classList.add('bad');
  }
}

function init() {
  initTabs();
  $('#year').textContent = new Date().getFullYear();

  const navToggle = $('#navToggle');
  const siteNav = $('#siteNav');
  navToggle.addEventListener('click', () => {
    const open = siteNav.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', String(open));
  });

  $('#studentForm').addEventListener('submit', handleStudentSubmit);
  $('#courseForm').addEventListener('submit', handleCourseSubmit);
  $('#enrollForm').addEventListener('submit', handleEnrollSubmit);
  $('#gradeForm').addEventListener('submit', handleGradeSubmit);
  $('#reportStudent').addEventListener('change', runStudentReport);
  $('#reportCourse').addEventListener('change', runCourseReport);
  $('#deptReportBtn').addEventListener('click', runDepartmentReport);
  $('#refreshBtn').addEventListener('click', refresh);

  // Course department select uses the same departments as students.
  const courseDept = $('#courseDept');
  courseDept.innerHTML = '<option value="">Select a department</option>';

  checkHealth();
  refresh().then(() => {
    courseDept.innerHTML = optionList(state.departments, 'DeptID', (d) => d.DeptName, 'Select a department');
    runDepartmentReport();
    runStudentReport();
    runCourseReport();
  });
}

document.addEventListener('DOMContentLoaded', init);
