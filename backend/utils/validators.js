// Small input validators shared by the controllers.

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function isText(value, max = 100) {
  return typeof value === 'string' && value.trim().length > 0 && value.trim().length <= max;
}

function isEmail(value) {
  return typeof value === 'string' && value.length <= 100 && EMAIL_RE.test(value.trim());
}

function isPositiveInt(value) {
  const n = Number(value);
  return Number.isInteger(n) && n > 0;
}

// Valid primary key from a URL parameter, or null.
function parseId(value) {
  const n = Number(value);
  return Number.isInteger(n) && n > 0 ? n : null;
}

// Trim string input, keep other types unchanged.
function text(value) {
  return typeof value === 'string' ? value.trim() : value;
}

module.exports = { isText, isEmail, isPositiveInt, parseId, text };
