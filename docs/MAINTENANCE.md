# Maintenance and Operations

This document covers day-to-day operation: start, stop, back up, restore,
monitor and change the Moraa University database system.

## 1. Configuration

Settings come from `backend/.env`. Start from the template:

```bash
cp backend/.env.example backend/.env
```

| Variable | Default | Meaning |
|----------|---------|---------|
| `DB_HOST` | `127.0.0.1` | MySQL host |
| `DB_PORT` | `3306` | MySQL port |
| `DB_USER` | `root` | MySQL user |
| `DB_PASSWORD` | empty | MySQL password |
| `DB_NAME` | `moraa_university` | Database name |
| `HOST` | `127.0.0.1` | API bind address |
| `PORT` | `3000` | API port |

`backend/.env` is git-ignored. Never commit real passwords.

## 2. Start and stop

Local, with Node:

```bash
npm install
npm run db:init     # first run only
npm start           # http://127.0.0.1:3000
npm run dev         # restarts when files change
```

With Docker:

```bash
docker compose up --build -d
docker compose logs -f app
docker compose down          # keeps data volume
docker compose down -v       # deletes data volume too
```

The app waits for the MySQL health check before it starts. API is on port
`3000`, MySQL on host port `3307`.

## 3. Backups

Run:

```bash
bash scripts/backup.sh
npm run backup      # same script
```

Output: `backups/moraa_YYYYmmdd_HHMMSS.sql`. The `backups/` folder is
git-ignored. The script reads `backend/.env`, so it uses the same settings as
the app. It uses `--single-transaction`, so the dump is consistent while the
app runs.

Schedule (Linux cron example, 02:00 every day):

```cron
0 2 * * * cd /opt/moraa && bash scripts/backup.sh >> backups/backup.log 2>&1
```

Windows: use Task Scheduler with Git Bash and the same script.

Keep three copies: the server disk, a second disk, and an off-site copy.
Delete dumps older than 30 days:

```bash
find backups -name 'moraa_*.sql' -mtime +30 -delete
```

## 4. Restore

```bash
bash scripts/restore.sh backups/moraa_20261213_020000.sql
```

With no argument, the script uses the newest dump. It creates the database if
needed, then loads the file.

Restore test: do it at least once a term on a spare machine. A backup you
never restored is not a backup.

## 5. Routine checks

| When | Check |
|------|-------|
| Daily | Backup finished, no error in `backups/backup.log` |
| Daily | `GET /api/health` returns `200` |
| Weekly | Disk space for `backups/` and the MySQL data folder |
| Weekly | Log for `500` responses |
| Monthly | Test a restore |
| Each term | Review grade values and GPA points with the registrar |

## 6. Logs

Every request writes one line to stdout:

```
2026-12-13T20:04:45.477Z POST /api/grades 201 1ms
```

Collect logs with `docker compose logs app` or the process manager you use.
A jump in `500` lines means the database connection or a query is broken.
Check `DB_*` values and that MySQL is up.

## 7. Indexing and performance

Every foreign-key column has an index: `idx_student_dept`, `idx_instructor_dept`,
`idx_course_dept`, `idx_enrollment_student` and `idx_enrollment_course`. These
indexes make the department joins and the student and course reports use an
index scan instead of a full table scan. `idx_enrollment_term` helps term
filters, and `uq_grade_enrollment` gives one indexed row per enrollment.

Rules for new queries:

1. Select explicit columns. Do not use `SELECT *`.
2. Filter and join on indexed columns.
3. Use `EXPLAIN` before you add a slow report.
4. Add an index only when a query needs it. Each index slows down inserts and
   updates.

```sql
EXPLAIN SELECT s.StudentID, s.FirstName, s.LastName
FROM Student s JOIN Department d ON d.DeptID = s.DeptID
WHERE s.DeptID = 1;
```

The API selects seven columns or fewer per row, and the dataset is small, so a
typical report answers in a few milliseconds on a laptop.

## 8. Change process for the schema

1. Take a backup first.
2. Edit `database/schema.sql`.
3. Write a migration file for existing databases, for example:
   `ALTER TABLE Course ADD COLUMN InstructorID INT, ADD FOREIGN KEY (InstructorID) REFERENCES Instructor(InstructorID);`
4. Update the controllers, the fake pool in `backend/tests/fakeDb.js` and
   `docs/API.md`.
5. Run `npm test`.
6. Test on a copy of the database, then apply to production.

Never change a live table by hand without a migration file. Keep the file in
the repository so you can repeat the change.

## 9. Common problems

| Symptom | Cause | Fix |
|---------|-------|-----|
| API starts but every request is `500` | MySQL not running or wrong `DB_*` | Start MySQL, check `backend/.env` |
| `ECONNREFUSED 127.0.0.1:3306` | MySQL on another host or port | Set `DB_HOST` and `DB_PORT` |
| `ER_ACCESS_DENIED_ERROR` | Wrong user or password | Fix `DB_USER` / `DB_PASSWORD` |
| `Duplicate entry` as `400` | Unique key hit (email or enrollment) | Use a different value |
| `Cannot add or update a child row` | Foreign key value does not exist | Create the department, student or course first |
| Dashboard shows "API offline" | Server not started, or another port | Start the server; check `PORT` |
| Port `3000` already in use | Another process holds it | Set `PORT=3001` in `backend/.env` |

## 10. Upgrade Node packages

```bash
cd backend
npm outdated
npm update
npm test
```

Do this in a branch. Run the tests before you deploy. Keep
`backend/package-lock.json` in the repository so installs are repeatable.

## 11. Handover checklist

- `backend/.env` values are in the team password store.
- The backup schedule is active and one restore was tested.
- The repository on GitHub is up to date.
- This document, `docs/API.md` and `docs/TESTING.md` match the code.
