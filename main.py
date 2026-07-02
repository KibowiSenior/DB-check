"""
DB CHECK — MySQL Database Status Checker & Raw Data Browser
-------------------------------------------------------------
SECURITY NOTE: This script contains live database credentials in plain
text. Never commit this file to a public repo or share it. For anything
beyond local personal use, move JDBC_URL into an environment variable,
e.g.:

    JDBC_URL = os.environ["FIVEM_JDBC_URL"]

and set it with `export FIVEM_JDBC_URL="jdbc:mysql://..."` before running.
"""

import pymysql
from urllib.parse import urlparse
import os
import sys
import time
from tabulate import tabulate
from colorama import init, Fore, Style

init(autoreset=True)

JDBC_URL = "jdbc:mysql://..."


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def clear():
    os.system("cls" if os.name == "nt" else "clear")


def parse_jdbc(jdbc_url):
    jdbc_url = jdbc_url.replace("jdbc:mysql://", "mysql://", 1)
    parsed = urlparse(jdbc_url)
    return {
        "host": parsed.hostname,
        "port": parsed.port or 3306,
        "user": parsed.username,
        "password": parsed.password,
        "database": parsed.path.lstrip("/"),
    }


def banner():
    print(Fore.CYAN + Style.BRIGHT + r"""
 ██████╗ ██████╗      ██████╗██╗  ██╗███████╗ ██████╗██╗  ██╗
██╔══██╗██╔══██╗    ██╔════╝██║  ██║██╔════╝██╔════╝██║ ██╔╝
██║  ██║██████╔╝    ██║     ███████║█████╗  ██║     █████╔╝
██║  ██║██╔══██╗    ██║     ██╔══██║██╔══╝  ██║     ██╔═██╗
██████╔╝██████╔╝    ╚██████╗██║  ██║███████╗╚██████╗██║  ██╗
╚═════╝ ╚═════╝      ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝
""")
    print(Fore.YELLOW + Style.BRIGHT + "          MYSQL DATABASE STATUS CHECKER & EXPLORER".center(64))
    print(Fore.WHITE + Style.DIM + "-" * 64 + "\n")


def spinner(msg, duration=0.6):
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end = time.time() + duration
    i = 0
    while time.time() < end:
        print(f"\r{Fore.CYAN}{frames[i % len(frames)]} {msg}", end="", flush=True)
        time.sleep(0.05)
        i += 1
    print("\r" + " " * (len(msg) + 4) + "\r", end="")


def log_ok(label, value=""):
    print(f"{Fore.GREEN}[+] {label:<20}{Style.RESET_ALL}{value}")


def log_bad(label, value=""):
    print(f"{Fore.RED}[-] {label:<20}{Style.RESET_ALL}{value}")


def log_info(label, value=""):
    print(f"{Fore.CYAN}[i] {label:<20}{Style.RESET_ALL}{value}")


# ---------------------------------------------------------------------------
# connection
# ---------------------------------------------------------------------------

def connect():
    db = parse_jdbc(JDBC_URL)
    spinner("Establishing connection...")
    conn = pymysql.connect(
        host=db["host"],
        port=db["port"],
        user=db["user"],
        password=db["password"],
        database=db["database"],
        connect_timeout=10,
        cursorclass=pymysql.cursors.Cursor,
    )
    return conn, db


def show_status(conn, db):
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
        cur.execute("SHOW STATUS LIKE 'Uptime'")
        uptime = cur.fetchone()[1]
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s",
            (db["database"],),
        )
        table_count = cur.fetchone()[0]

    print()
    log_ok("TARGET REACHED")
    log_ok("AUTHENTICATION", "SUCCESSFUL")
    log_ok("DATABASE STATUS", "ONLINE")
    log_info("HOST", f"{db['host']}:{db['port']}")
    log_info("DATABASE", db["database"])
    log_info("MYSQL VERSION", version)
    log_info("UPTIME (s)", uptime)
    log_info("TABLE COUNT", table_count)
    print()


# ---------------------------------------------------------------------------
# data browsing
# ---------------------------------------------------------------------------

def list_tables(conn):
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        rows = cur.fetchall()

    if not rows:
        print(Fore.YELLOW + "No tables found.")
        return []

    tables = [r[0] for r in rows]
    table_rows = []
    with conn.cursor() as cur:
        for t in tables:
            try:
                cur.execute(f"SELECT COUNT(*) FROM `{t}`")
                count = cur.fetchone()[0]
            except Exception:
                count = "?"
            table_rows.append((t, count))

    print()
    print(tabulate(table_rows, headers=["Table", "Rows"], tablefmt="fancy_grid"))
    print()
    return tables


def view_table(conn, table, limit=25):
    with conn.cursor() as cur:
        try:
            cur.execute(f"SELECT * FROM `{table}` LIMIT %s", (limit,))
        except Exception as e:
            log_bad("QUERY FAILED", str(e))
            return
        rows = cur.fetchall()
        headers = [desc[0] for desc in cur.description]

    print()
    if rows:
        print(tabulate(rows, headers=headers, tablefmt="fancy_grid", maxcolwidths=25))
    else:
        print(Fore.YELLOW + "Table is empty.")
    print()


def run_raw_query(conn):
    print(Fore.YELLOW + "\nEnter raw SQL. SELECT recommended for safety.")
    print(Fore.YELLOW + "Type 'back' to return to the menu.\n")
    query = input(Fore.CYAN + "SQL> " + Style.RESET_ALL).strip()
    if query.lower() in ("back", "exit", "quit", ""):
        return

    is_write = query.strip().split()[0].lower() not in ("select", "show", "describe", "desc", "explain")
    if is_write:
        confirm = input(
            Fore.RED + f"[!] This looks like a write/DDL query ('{query.split()[0]}'). "
            "Type YES to confirm: " + Style.RESET_ALL
        )
        if confirm != "YES":
            print(Fore.YELLOW + "Cancelled.")
            return

    with conn.cursor() as cur:
        try:
            cur.execute(query)
        except Exception as e:
            log_bad("QUERY FAILED", str(e))
            return

        if cur.description:
            rows = cur.fetchmany(200)
            headers = [desc[0] for desc in cur.description]
            print()
            print(tabulate(rows, headers=headers, tablefmt="fancy_grid", maxcolwidths=25))
            if cur.rowcount > 200:
                print(Fore.YELLOW + f"(showing first 200 of {cur.rowcount} rows)")
            print()
        else:
            conn.commit()
            log_ok("ROWS AFFECTED", cur.rowcount)


# ---------------------------------------------------------------------------
# menu
# ---------------------------------------------------------------------------

def menu(conn):
    tables_cache = []
    while True:
        print(Fore.MAGENTA + Style.BRIGHT + "\n== MENU ==")
        print(" 1) Refresh status")
        print(" 2) List tables")
        print(" 3) View table contents")
        print(" 4) Run raw SQL query")
        print(" 5) Exit")
        choice = input(Fore.CYAN + "\n> " + Style.RESET_ALL).strip()

        if choice == "1":
            db = parse_jdbc(JDBC_URL)
            show_status(conn, db)
        elif choice == "2":
            tables_cache = list_tables(conn)
        elif choice == "3":
            if not tables_cache:
                tables_cache = list_tables(conn)
            if not tables_cache:
                continue
            name = input(Fore.CYAN + "Table name: " + Style.RESET_ALL).strip()
            if name in tables_cache:
                view_table(conn, name)
            else:
                log_bad("UNKNOWN TABLE", name)
        elif choice == "4":
            run_raw_query(conn)
        elif choice == "5":
            print(Fore.YELLOW + "Closing connection...")
            break
        else:
            print(Fore.RED + "Invalid choice.")


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def main():
    clear()
    banner()

    try:
        conn, db = connect()
    except Exception as e:
        print()
        log_bad("CONNECTION FAILED")
        log_bad("DATABASE STATUS", "OFFLINE")
        log_bad("ERROR", str(e))
        sys.exit(1)

    show_status(conn, db)
    try:
        menu(conn)
    finally:
        conn.close()
        print(Fore.GREEN + "Connection closed. Bye!")


if __name__ == "__main__":
    main()
