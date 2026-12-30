"""Persist each browser's imported public repositories in SQLite."""
import json
import os
import sqlite3
from contextlib import closing

DATABASE = os.getenv("CODEPILOT_DATABASE", "codepilot.db")


def connect():
    conn = sqlite3.connect(DATABASE, timeout=5)
    conn.execute("""CREATE TABLE IF NOT EXISTS repositories (
        workspace TEXT NOT NULL, name TEXT NOT NULL, metadata TEXT NOT NULL,
        PRIMARY KEY (workspace, name)
    )""")
    return conn


def list_repositories(workspace: str) -> list[dict]:
    with closing(connect()) as conn:
        rows = conn.execute("SELECT metadata FROM repositories WHERE workspace=? ORDER BY name", (workspace,))
        return [json.loads(row[0]) for row in rows]


def save_repository(workspace: str, repo: dict) -> None:
    with closing(connect()) as conn, conn:
        conn.execute(
            "INSERT INTO repositories VALUES (?, ?, ?) ON CONFLICT(workspace,name) DO UPDATE SET metadata=excluded.metadata",
            (workspace, repo["full_name"].lower(), json.dumps(repo)),
        )


def remove_repository(workspace: str, name: str) -> None:
    with closing(connect()) as conn, conn:
        conn.execute("DELETE FROM repositories WHERE workspace=? AND name=?", (workspace, name.lower()))



def report_table(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS analysis_reports (
        workspace TEXT NOT NULL, id TEXT NOT NULL, created_at TEXT NOT NULL,
        payload TEXT NOT NULL, PRIMARY KEY(workspace, id)
    )""")


def save_report(workspace: str, report: dict):
    with closing(connect()) as conn, conn:
        report_table(conn)
        conn.execute("INSERT INTO analysis_reports VALUES (?, ?, ?, ?)",
                     (workspace, report["id"], report["created_at"], json.dumps(report)))
        conn.execute("""DELETE FROM analysis_reports WHERE workspace=? AND id NOT IN
                       (SELECT id FROM analysis_reports WHERE workspace=? ORDER BY created_at DESC LIMIT 20)""",
                     (workspace, workspace))


def list_reports(workspace: str):
    with closing(connect()) as conn:
        report_table(conn)
        rows = conn.execute("SELECT payload FROM analysis_reports WHERE workspace=? ORDER BY created_at DESC LIMIT 20", (workspace,))
        return [json.loads(row[0]) for row in rows]
