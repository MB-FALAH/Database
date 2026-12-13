// Create schema and load sample data. Safe to run again: it skips existing data.
const fs = require('fs');
const path = require('path');
const mysql = require('mysql2/promise');
require('dotenv').config({ path: path.join(__dirname, '..', '.env') });

const DB_NAME = process.env.DB_NAME || 'kateb_university';
const baseConfig = {
  host: process.env.DB_HOST || '127.0.0.1',
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER || 'root',
  password: process.env.DB_PASSWORD || '',
  multipleStatements: true
};

async function main() {
  const root = path.join(__dirname, '..', '..', 'database');
  const conn = await mysql.createConnection(baseConfig);

  const [dbs] = await conn.query('SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = ?', [DB_NAME]);
  if (dbs.length === 0) {
    const schema = fs.readFileSync(path.join(root, 'schema.sql'), 'utf8');
    await conn.query(schema);
    console.log(`Created database ${DB_NAME} and tables.`);
  } else {
    console.log(`Database ${DB_NAME} exists. Schema step skipped.`);
  }
  await conn.end();

  const db = await mysql.createConnection({ ...baseConfig, database: DB_NAME });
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
