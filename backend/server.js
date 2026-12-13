// Start the API server and close the DB pool on shutdown.
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '.env') });

const app = require('./app');
const { pool } = require('./db');

// Ignore an empty or non-numeric PORT from the shell, then use 3000.
const parsedPort = Number(process.env.PORT);
const PORT = Number.isInteger(parsedPort) && parsedPort > 0 ? parsedPort : 3000;
const HOST = (process.env.HOST || '').trim() || '127.0.0.1';

const server = app.listen(PORT, HOST, () => {
  console.log(`Moraa University API listening on http://${HOST}:${PORT}`);
});

function shutdown() {
  server.close(() => {
    pool.end().finally(() => process.exit(0));
  });
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
