// Create the database, apply schema + constraints, and load sample data.
// Safe to run again: tables use IF NOT EXISTS and data loads only when empty.
const fs = require('fs');
const path = require('path');
const mysql = require('mysql2/promise');
require('dotenv').config({ path: path.join(__dirname, '..', '.env') });

const DB_NAME = process.env.DB_NAME || 'moraa_university';
const baseConfig = {
  host: process.env.DB_HOST || '127.0.0.1',
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER || 'root',
  password: process.env.DB_PASSWORD || '',
  multipleStatements: true
};

async function main() {
  const root = path.join(__dirname, '..', '..', 'database');

  // 1. Database, tables, keys, indexes and CHECK constraints.
  const conn = await mysql.createConnection(baseConfig);
  const schema = fs.readFileSync(path.join(root, 'schema.sql'), 'utf8');
  await conn.query(schema);
  console.log(`Schema applied to ${DB_NAME}.`);
  await conn.end();

  // 2. Views, stored procedure and triggers.
  const db = await mysql.createConnection({ ...baseConfig, database: DB_NAME });
  const constraints = fs.readFileSync(path.join(root, 'constraints.sql'), 'utf8');
  await db.query(constraints);
  console.log('Views, procedure and triggers applied.');

  // 3. Sample data only when the Department table is empty.
  const [counts] = await db.query('SELECT COUNT(*) AS n FROM Department');
  if (counts[0].n === 0) {
    const sample = fs.readFileSync(path.join(root, 'sample_data.sql'), 'utf8');
    await db.query(sample);
    console.log('Sample data loaded.');
  } else {
    console.log('Sample data already present. Load skipped.');
  }
  await db.end();
}

main().catch((err) => {
  console.error('db:init failed:', err.message);
  process.exit(1);
});
