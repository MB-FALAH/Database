// Routes for /api/departments.
const express = require('express');
const c = require('../controllers/departments');
const router = express.Router();

router.get('/', c.list);
router.get('/:id', c.getById);
router.post('/', c.create);
router.put('/:id', c.update);
router.delete('/:id', c.remove);

module.exports = router;
