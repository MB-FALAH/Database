// Not-found and global error handlers with clear JSON responses.

function notFound(req, res) {
  res.status(404).json({ error: `Route not found: ${req.method} ${req.originalUrl}` });
}

// Map common MySQL errors to client-friendly messages.
function mapDbError(err) {
  if (err && err.code === 'ER_DUP_ENTRY') {
    return { status: 400, message: 'Duplicate value for a unique field.' };
  }
  if (err && err.code === 'ER_ROW_IS_REFERENCED_2') {
    return { status: 400, message: 'Record is used by other records and cannot be deleted.' };
  }
  if (err && err.code === 'ER_NO_REFERENCED_ROW_2') {
    return { status: 400, message: 'A referenced record does not exist.' };
  }
  return { status: 500, message: 'Internal server error.' };
}

// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
  if (err && err.type === 'entity.parse.failed') {
    return res.status(400).json({ error: 'Invalid JSON body.' });
  }
  const { status, message } = mapDbError(err);
  if (status === 500) {
    console.error(err);
  }
  res.status(status).json({ error: message });
}

module.exports = { notFound, errorHandler };
