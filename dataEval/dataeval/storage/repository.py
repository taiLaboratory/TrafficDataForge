from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from dataeval.storage.database import dumps_json, loads_json, row_to_dict


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_dataset(
    conn: sqlite3.Connection,
    *,
    dataset_id: str,
    name: str,
    dataset_type: str,
    domain: str,
    manifest_path: str,
) -> None:
    now = utc_now()
    conn.execute(
        """
        INSERT INTO datasets (id, name, dataset_type, domain, manifest_path, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            dataset_type = excluded.dataset_type,
            domain = excluded.domain,
            manifest_path = excluded.manifest_path,
            updated_at = excluded.updated_at
        """,
        (dataset_id, name, dataset_type, domain, manifest_path, now, now),
    )
    conn.commit()


def list_datasets(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT
            d.*,
            r.generated_at AS latest_generated_at,
            r.final_score AS latest_score,
            r.risk_level AS latest_risk_level,
            r.high_quality_candidate AS high_quality_candidate
        FROM datasets d
        LEFT JOIN evaluation_reports r
            ON r.id = (
                SELECT id FROM evaluation_reports
                WHERE dataset_id = d.id
                ORDER BY generated_at DESC, id DESC
                LIMIT 1
            )
        ORDER BY d.updated_at DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def get_dataset(conn: sqlite3.Connection, dataset_id: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
    return row_to_dict(row)


def create_task(conn: sqlite3.Connection, dataset_id: str, status: str = "运行中", message: str | None = None) -> int:
    cur = conn.execute(
        """
        INSERT INTO evaluation_tasks (dataset_id, status, created_at, message)
        VALUES (?, ?, ?, ?)
        """,
        (dataset_id, status, utc_now(), message),
    )
    conn.commit()
    return int(cur.lastrowid)


def finish_task(
    conn: sqlite3.Connection,
    *,
    task_id: int,
    status: str,
    report_id: int | None = None,
    message: str | None = None,
) -> None:
    conn.execute(
        """
        UPDATE evaluation_tasks
        SET status = ?, finished_at = ?, report_id = ?, message = ?
        WHERE id = ?
        """,
        (status, utc_now(), report_id, message, task_id),
    )
    conn.commit()


def list_tasks(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT t.*, d.name AS dataset_name
        FROM evaluation_tasks t
        JOIN datasets d ON d.id = t.dataset_id
        ORDER BY t.created_at DESC, t.id DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def save_report(conn: sqlite3.Connection, *, dataset_id: str, report: dict[str, Any]) -> int:
    summary = report["summary"]
    cur = conn.execute(
        """
        INSERT INTO evaluation_reports (
            dataset_id,
            generated_at,
            final_score,
            risk_level,
            high_quality_candidate,
            report_json
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            dataset_id,
            report["generated_at"],
            summary["总评分"],
            summary["风险等级"],
            1 if summary["高质量候选"] else 0,
            dumps_json(report),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_reports(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT r.id, r.dataset_id, d.name AS dataset_name, d.domain, r.generated_at,
               r.final_score, r.risk_level, r.high_quality_candidate
        FROM evaluation_reports r
        JOIN datasets d ON d.id = r.dataset_id
        ORDER BY r.generated_at DESC, r.id DESC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def latest_report(conn: sqlite3.Connection) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT report_json FROM evaluation_reports
        ORDER BY generated_at DESC, id DESC
        LIMIT 1
        """
    ).fetchone()
    return loads_json(row["report_json"]) if row else None


def get_report(conn: sqlite3.Connection, report_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT report_json FROM evaluation_reports WHERE id = ?", (report_id,)).fetchone()
    return loads_json(row["report_json"]) if row else None


def replace_operators(conn: sqlite3.Connection, operators: list[dict[str, Any]]) -> None:
    now = utc_now()
    with conn:
        conn.execute("DELETE FROM operators")
        conn.executemany(
            """
            INSERT INTO operators (
                id, name, dimension_id, dimension_name, indicator_id,
                indicator_name, status, source, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    item["id"],
                    item["name"],
                    item["dimension_id"],
                    item["dimension_name"],
                    item["indicator_id"],
                    item["indicator_name"],
                    item["status"],
                    item["source"],
                    now,
                )
                for item in operators
            ],
        )


def list_operators(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM operators
        ORDER BY dimension_id, indicator_id, id
        """
    ).fetchall()
    return [dict(row) for row in rows]
