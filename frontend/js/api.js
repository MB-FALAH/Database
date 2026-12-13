// Small fetch wrapper for the Kateb University API.
// The API is served by the same Express app, so the base path is relative by default.
const API_BASE = window.API_BASE || '/api';

async function request(path, options = {}) {
  const config = {
    headers: { 'Content-Type': 'application/json' },
    ...options
  };
  if (config.body && typeof config.body !== 'string') {
    config.body = JSON.stringify(config.body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, config);
  } catch (networkError) {
    throw new Error('Cannot reach the API. Is the server running?');
  }

  if (response.status === 204) return null;

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (parseError) {
      data = null;
    }
  }

  if (!response.ok) {
    const message = (data && data.error) || `Request failed with status ${response.status}.`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

const api = {
  health: () => request('/health'),

  list: (entity) => request(`/${entity}`),
  get: (entity, id) => request(`/${entity}/${id}`),
  create: (entity, body) => request(`/${entity}`, { method: 'POST', body }),
  update: (entity, id, body) => request(`/${entity}/${id}`, { method: 'PUT', body }),
  remove: (entity, id) => request(`/${entity}/${id}`, { method: 'DELETE' }),

  reports: {
    studentPerformance: (studentId) => request(`/reports/student-performance/${studentId}`),
    courseEnrollment: (courseId) => request(`/reports/course-enrollment/${courseId}`),
    departmentSummary: () => request('/reports/department-summary')
  }
};

window.api = api;
