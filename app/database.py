import sqlite3
from datetime import datetime, timedelta

from app.checker import CheckResult, load_hosts

DB_PATH = "monitor.db"


def get_connection() -> sqlite3.Connection:
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they do not exist and seed hosts from YAML."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS hosts (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL UNIQUE,
                type  TEXT NOT NULL,
                url   TEXT,
                host  TEXT,
                port  INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS checks (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                host_id           INTEGER NOT NULL,
                checked_at        TEXT NOT NULL,
                is_up             INTEGER NOT NULL,
                response_time_ms  REAL,
                status_code       INTEGER,
                error             TEXT,
                FOREIGN KEY (host_id) REFERENCES hosts (id)
            )
            """
        )
    seed_hosts_from_yaml()


def seed_hosts_from_yaml() -> None:
    """If the hosts table is empty, fill it from config/hosts.yaml."""
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM hosts").fetchone()[0]
        if count > 0:
            return
        for h in load_hosts():
            conn.execute(
                "INSERT INTO hosts (name, type, url, host, port) VALUES (?, ?, ?, ?, ?)",
                (h["name"], h["type"], h.get("url"), h.get("host"), h.get("port")),
            )


def get_all_hosts() -> list[dict]:
    """Return all hosts as a list of dicts."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, type, url, host, port FROM hosts ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def get_host(host_id: int) -> dict | None:
    """Return one host by id, or None if it does not exist."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, type, url, host, port FROM hosts WHERE id = ?",
            (host_id,),
        ).fetchone()
    return dict(row) if row else None


def save_results(results: list[CheckResult]) -> None:
    """Save check results. Results of unknown hosts are skipped."""
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        for r in results:
            row = conn.execute(
                "SELECT id FROM hosts WHERE name = ?", (r.name,)
            ).fetchone()
            if row is None:
                continue
            conn.execute(
                """
                INSERT INTO checks
                    (host_id, checked_at, is_up, response_time_ms, status_code, error)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (row["id"], now, int(r.is_up), r.response_time_ms, r.status_code, r.error),
            )


def get_stats(hours: int = 24) -> list[dict]:
    """Uptime % and response times for all hosts for the last N hours."""
    since = (datetime.now() - timedelta(hours=hours)).isoformat(timespec="seconds")
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                h.name                                    AS name,
                COUNT(*)                                  AS total_checks,
                ROUND(100.0 * SUM(c.is_up) / COUNT(*), 1) AS uptime_percent,
                ROUND(AVG(c.response_time_ms), 1)         AS avg_response_ms,
                ROUND(MAX(c.response_time_ms), 1)         AS max_response_ms
            FROM checks c
            JOIN hosts h ON h.id = c.host_id
            WHERE c.checked_at >= ?
            GROUP BY h.id
            ORDER BY h.name
            """,
            (since,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_host_stats(host_id: int, hours: int = 24) -> dict:
    """Uptime % and response times for ONE host for the last N hours."""
    since = (datetime.now() - timedelta(hours=hours)).isoformat(timespec="seconds")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*)                                AS total_checks,
                ROUND(100.0 * SUM(is_up) / COUNT(*), 1) AS uptime_percent,
                ROUND(AVG(response_time_ms), 1)         AS avg_response_ms,
                ROUND(MAX(response_time_ms), 1)         AS max_response_ms
            FROM checks
            WHERE host_id = ? AND checked_at >= ?
            """,
            (host_id, since),
        ).fetchone()
    return dict(row)