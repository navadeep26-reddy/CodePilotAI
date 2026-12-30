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
