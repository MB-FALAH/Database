// Routes for /api/reports.
const express = require('express');
const c = require('../controllers/reports');
const router = express.Router();

router.get('/student-performance/:studentId', c.studentPerformance);
router.get('/course-enrollment/:courseId', c.courseEnrollment);
router.get('/department-summary', c.departmentSummary);

module.exports = router;
