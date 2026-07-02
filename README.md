# DB Check — MySQL Status Checker & Data Browser

A small interactive CLI tool for checking the health of a MySQL database
and browsing its contents. Built on top of `pymysql`, with colored output
(`colorama`) and formatted tables (`tabulate`).

> ⚠️ **Security note:** The script currently embeds live database
> credentials in plain text at the top of the file. Only run this against
> a database you own or are explicitly authorized to access. Never commit
> this file with real credentials to a public repo, and never share it
> with anyone who shouldn't have that database access. See
> **Configuration** below for how to move credentials out of the file.

## Features

- Parses a JDBC-style MySQL connection string
- Connection health check: reachability, auth, MySQL version, uptime, table count
- Lists all tables in the database along with row counts
- View the contents of any table (first 25 rows, formatted as a table)
- Run raw SQL queries interactively
  - Non-`SELECT`/`SHOW`/`DESCRIBE`/`EXPLAIN` statements require typing `YES` to confirm, as a guard against accidental writes/DDL

## Requirements

- Python 3.8+
- Dependencies:

```bash
pip install pymysql colorama tabulate
```

## Configuration

By default, `JDBC_URL` is hardcoded near the top of the script:

```python
JDBC_URL = "jdbc:mysql://user:password@host:3306/database_name"
```

**Recommended:** move this into an environment variable instead of
leaving it in the source file:

```python
import os
JDBC_URL = os.environ["DB_JDBC_URL"]
```

Then set it before running:

```bash
export DB_JDBC_URL="jdbc:mysql://user:password@host:3306/database_name"
python db_checker.py
```

This keeps credentials out of version control and out of anything you
might share (screenshots, zipped folders, etc.).

## Usage

```bash
python db_checker.py
```

On launch, the tool will:

1. Parse the connection string
2. Attempt to connect (with a short spinner)
3. Print a status report (host, database, MySQL version, uptime, table count)
4. Drop into an interactive menu:

```
== MENU ==
 1) Refresh status
 2) List tables
 3) View table contents
 4) Run raw SQL query
 5) Exit
```

### Menu options

| Option | Description |
|--------|-------------|
| 1 | Re-runs the status check (useful if the connection was idle) |
| 2 | Lists every table in the database with its row count |
| 3 | Prompts for a table name and shows its first 25 rows |
| 4 | Opens a prompt to run any SQL query; write/DDL statements require confirmation |
| 5 | Closes the connection and exits |

## Failure behavior

If the connection fails (bad credentials, unreachable host, network
issue, etc.), the tool prints an `OFFLINE` status along with the
underlying error message and exits with a non-zero status code — handy
if you want to wire this into a monitoring script or cron job.

## Notes

- Raw SQL results are capped at 200 displayed rows to keep the terminal readable.
- Table previews are capped at 25 rows by default (`view_table(conn, table, limit=25)` — adjust the `limit` argument if you need more).
