// Quick connection check: uses the same pool as the API.
// Run: npm run db:check
const { pool } = require('../db');
const dbName = process.env.DB_NAME || 'moraa_university';

(async () => {
  const [rows] = await pool.execute('SELECT COUNT(*) AS n FROM Student');
  console.log(`Connected to MySQL database "${dbName}".`);
  console.log(`SELECT COUNT(*) AS n FROM Student -> ${rows[0].n}`);
  await pool.end();
})().catch(async (err) => {
  console.error('Connection check failed:', err.message);
  try {
    await pool.end();
  } catch (e) {
    // ignore close error
  }
  process.exit(1);
});
