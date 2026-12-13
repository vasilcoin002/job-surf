"""Tests for SQLite JobStorage."""

from jobsurf.models import Job
from jobsurf.storage import JobStorage


def _job(uid: str, title: str = "Java Developer") -> Job:
    site_id = uid.split(":")[0]
    return Job(
        uid=uid,
        site_id=site_id,
        company="Acme",
        title=title,
        location="Prague",
        url=f"https://example.com/{uid}",
    )


def test_sync_marks_new_and_deactivates_missing() -> None:
    with JobStorage(":memory:") as storage:
        # First sync: 2 new jobs
        added = storage.sync_site("acme", [_job("acme:1"), _job("acme:2")])
        assert [j.uid for j in added] == ["acme:1", "acme:2"]
        assert len(storage.get_unseen_jobs()) == 2

        # Mark only the first as seen
        assert storage.mark_seen(["acme:1"]) == 1
        assert [j.uid for j in storage.get_unseen_jobs()] == ["acme:2"]

        # Second sync: acme:2 disappeared, acme:3 appeared
        added2 = storage.sync_site("acme", [_job("acme:1"), _job("acme:3")])
        assert [j.uid for j in added2] == ["acme:3"]

        # Unseen active jobs: only acme:3 (acme:2 is inactive)
        assert [j.uid for j in storage.get_unseen_jobs()] == ["acme:3"]

        all_rows = storage.list_jobs(active_only=False)
        by_uid = {r["uid"]: r for r in all_rows}
        assert by_uid["acme:1"]["is_active"] == 1 and by_uid["acme:1"]["is_seen"] == 1
        assert by_uid["acme:2"]["is_active"] == 0
        assert by_uid["acme:3"]["is_active"] == 1 and by_uid["acme:3"]["is_seen"] == 0
