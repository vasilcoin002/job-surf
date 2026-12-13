"""SQLite storage for tracking seen vs. new job postings."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from jobsurf.models import Job

DEFAULT_DB_PATH = Path("data/jobs.db")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    uid TEXT PRIMARY KEY,
    site_id TEXT NOT NULL,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    is_seen INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_jobs_seen ON jobs(is_seen, is_active);
CREATE INDEX IF NOT EXISTS idx_jobs_site ON jobs(site_id, is_active);
"""


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class JobStorage:
    """Persistence layer backed by SQLite."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA_SQL)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "JobStorage":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def sync_site(self, site_id: str, jobs: list[Job]) -> list[Job]:
        """Upsert active jobs for a site, deactivate missing ones, and return newly inserted jobs."""
        now = _utc_now()
        deduped: dict[str, Job] = {job.uid: job for job in jobs}
        uids = list(deduped.keys())

        with self._conn:
            existing_rows = self._conn.execute(
                "SELECT uid, is_seen FROM jobs WHERE site_id = ?",
                (site_id,),
            ).fetchall()
            existing_uids = {row["uid"] for row in existing_rows}

            newly_added: list[Job] = []
            for uid, job in deduped.items():
                if uid in existing_uids:
                    self._conn.execute(
                        """
                        UPDATE jobs
                        SET company = ?, title = ?, location = ?, url = ?,
                            last_seen_at = ?, is_active = 1
                        WHERE uid = ?
                        """,
                        (job.company, job.title, job.location, job.url, now, uid),
                    )
                else:
                    self._conn.execute(
                        """
                        INSERT INTO jobs (
                            uid, site_id, company, title, location, url,
                            first_seen_at, last_seen_at, is_seen, is_active
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 1)
                        """,
                        (uid, site_id, job.company, job.title, job.location, job.url, now, now),
                    )
                    newly_added.append(job)

            if uids:
                placeholders = ",".join("?" for _ in uids)
                self._conn.execute(
                    f"UPDATE jobs SET is_active = 0 WHERE site_id = ? AND uid NOT IN ({placeholders})",
                    [site_id, *uids],
                )
            else:
                self._conn.execute(
                    "UPDATE jobs SET is_active = 0 WHERE site_id = ?",
                    (site_id,),
                )

        return newly_added

    def get_unseen_jobs(self, site_id: str | None = None) -> list[Job]:
        """Return all active jobs where is_seen = 0."""
        query = """
            SELECT uid, site_id, company, title, location, url
            FROM jobs
            WHERE is_seen = 0 AND is_active = 1
        """
        params: list[object] = []
        if site_id is not None:
            query += " AND site_id = ?"
            params.append(site_id)
        query += " ORDER BY company, title"

        rows = self._conn.execute(query, params).fetchall()
        return [
            Job(
                uid=row["uid"],
                site_id=row["site_id"],
                company=row["company"],
                title=row["title"],
                location=row["location"],
                url=row["url"],
            )
            for row in rows
        ]

    def mark_seen(self, uids: list[str]) -> int:
        """Mark the given job UIDs as seen. Returns count of updated rows."""
        if not uids:
            return 0
        with self._conn:
            placeholders = ",".join("?" for _ in uids)
            cur = self._conn.execute(
                f"UPDATE jobs SET is_seen = 1 WHERE uid IN ({placeholders})",
                uids,
            )
            return cur.rowcount

    def list_jobs(
        self,
        *,
        active_only: bool = True,
        seen: bool | None = None,
        site_id: str | None = None,
    ) -> list[dict[str, object]]:
        """Query stored jobs with optional filters."""
        conditions: list[str] = []
        params: list[object] = []
        if active_only:
            conditions.append("is_active = 1")
        if seen is not None:
            conditions.append("is_seen = ?")
            params.append(1 if seen else 0)
        if site_id is not None:
            conditions.append("site_id = ?")
            params.append(site_id)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self._conn.execute(
            f"""
            SELECT uid, site_id, company, title, location, url,
                   first_seen_at, last_seen_at, is_seen, is_active
            FROM jobs
            {where}
            ORDER BY is_seen ASC, company ASC, title ASC
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]
