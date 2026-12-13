// Express app: middleware, API routes, static frontend, error handling.
const express = require('express');
const cors = require('cors');
const path = require('path');
const requestLogger = require('./middleware/requestLogger');
const { notFound, errorHandler } = require('./middleware/errorHandler');

const app = express();

app.use(cors());
app.use(express.json());
// Make missing JSON bodies safe for the validators.
app.use((req, res, next) => {
  if (!req.body) req.body = {};
  next();
});
app.use(requestLogger);

// Health check used by Docker and the frontend.
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', service: 'moraa-university-api', time: new Date().toISOString() });
});

app.use('/api/departments', require('./routes/departments'));
app.use('/api/students', require('./routes/students'));
app.use('/api/instructors', require('./routes/instructors'));
app.use('/api/courses', require('./routes/courses'));
app.use('/api/enrollments', require('./routes/enrollments'));
app.use('/api/grades', require('./routes/grades'));
app.use('/api/reports', require('./routes/reports'));

// Serve the plain HTML frontend from the same server.
app.use(express.static(path.join(__dirname, '..', 'frontend')));

app.use(notFound);
app.use(errorHandler);

module.exports = app;
