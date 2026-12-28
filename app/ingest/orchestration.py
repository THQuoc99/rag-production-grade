"""Durable job checkpoints, page-level resume/retry, cancel fencing, and tenant/KB quotas."""

import json
import time

from app.core.errors import Problem
from app.db.orchestration import installed

DEFAULT_MAX_ACTIVE_JOBS = 16
DEFAULT_MAX_DOCUMENTS = 500
DEFAULT_MAX_TOTAL_BYTES = 512 * 1024 * 1024


def ensure_checkpoint(
    s,
    job,
    *,
    stage: str,
    total_units: int | None = None,
    completed_units: int = 0,
    started_at: float | None = None,
):
    if not installed(s):
        return
    now = time.time()
    existing = s.one(
        "SELECT 1 FROM job_checkpoints WHERE job_id=?", (job["job_id"],)
    )
    if existing:
        return
    s.execute(
        """INSERT INTO job_checkpoints(
            tenant,kb_id,document_id,revision,job_id,stage,
            total_units,completed_units,cancel_requested,started_at,updated_at,checkpoint_json
        ) VALUES(?,?,?,?,?,?,?,?,0,?,?,?)""",
        (
            job["tenant"],
            job["kb_id"],
            job["document_id"],
            job["revision"],
            job["job_id"],
            stage,
            total_units,
            completed_units,
            started_at if started_at is not None else now,
            now,
            "{}",
        ),
    )


def is_cancelled(s, job_id: str) -> bool:
    if not installed(s):
        return False
    row = s.one(
        "SELECT cancel_requested, stage FROM job_checkpoints WHERE job_id=?",
        (job_id,),
    )
    return bool(row and (row["cancel_requested"] == 1 or row["stage"] == "cancelled"))


def update_checkpoint(
    db,
    job,
    *,
    stage: str | None = None,
    total_units: int | None = None,
    completed_units: int | None = None,
    patch: dict | None = None,
) -> bool:
    """Update durable job checkpoint if the job still holds its lease and is not cancelled."""
    with db.session(write=True) as s:
        if not installed(s):
            return True
        if is_cancelled(s, job["job_id"]):
            return False
        if "owner" in job and job["owner"]:
            active = s.one(
                "SELECT 1 FROM jobs WHERE job_id=? AND owner=? AND state='running'",
                (job["job_id"], job["owner"]),
            )
            if not active:
                return False
        ensure_checkpoint(s, job, stage=stage or "running")
        row = s.one(
            "SELECT stage,total_units,completed_units,checkpoint_json FROM job_checkpoints WHERE job_id=?",
            (job["job_id"],),
        )
        data = json.loads(row["checkpoint_json"] or "{}") if row else {}
        if patch:
            data.update(patch)
        s.execute(
            """UPDATE job_checkpoints
               SET stage=?, total_units=?, completed_units=?, updated_at=?, checkpoint_json=?
               WHERE job_id=?""",
            (
                stage if stage is not None else (row["stage"] if row else "running"),
                total_units if total_units is not None else (row["total_units"] if row else None),
                completed_units if completed_units is not None else (row["completed_units"] if row else 0),
                time.time(),
                json.dumps(data, ensure_ascii=False),
                job["job_id"],
            ),
        )
        return True


def init_page_checkpoints(db, job, page_numbers: list[int], inspected: dict | None = None):
    with db.session(write=True) as s:
        if not installed(s):
            return
        ensure_checkpoint(
            s,
            job,
            stage="extracting_pages",
            total_units=len(page_numbers),
            completed_units=0,
        )
        now = time.time()
        for page in page_numbers:
            existing = s.one(
                "SELECT status FROM job_page_checkpoints WHERE job_id=? AND page_number=?",
                (job["job_id"], page),
            )
            if not existing:
                s.execute(
                    """INSERT INTO job_page_checkpoints(
                        tenant,kb_id,document_id,revision,job_id,page_number,status,updated_at
                    ) VALUES(?,?,?,?,?,?,'pending',?)""",
                    (
                        job["tenant"],
                        job["kb_id"],
                        job["document_id"],
                        job["revision"],
                        job["job_id"],
                        page,
                        now,
                    ),
                )
        if inspected is not None:
            row = s.one(
                "SELECT checkpoint_json FROM job_checkpoints WHERE job_id=?",
                (job["job_id"],),
            )
            data = json.loads(row["checkpoint_json"] or "{}") if row else {}
            data["inspected"] = inspected
            s.execute(
                "UPDATE job_checkpoints SET checkpoint_json=?, updated_at=? WHERE job_id=?",
                (json.dumps(data, ensure_ascii=False), now, job["job_id"]),
            )


def load_page_checkpoints(db, job) -> tuple[dict | None, dict[int, dict]]:
    with db.session() as s:
        if not installed(s):
            return None, {}
        cp = s.one(
            "SELECT checkpoint_json FROM job_checkpoints WHERE job_id=?",
            (job["job_id"],),
        )
        inspected = (
            json.loads(cp["checkpoint_json"] or "{}").get("inspected")
            if cp
            else None
        )
        rows = s.all(
            "SELECT * FROM job_page_checkpoints WHERE job_id=? ORDER BY page_number",
            (job["job_id"],),
        )
        return inspected, {row["page_number"]: dict(row) for row in rows}


def save_page_batch_result(
    db,
    job,
    page_numbers: list[int],
    batch_result: dict | None = None,
    *,
    error: str | None = None,
) -> bool:
    """Persist per-page OCR results if the job is still leased, uncancelled, and current."""
    with db.session(write=True) as s:
        if not installed(s):
            return True
        if is_cancelled(s, job["job_id"]):
            return False
        active = s.one(
            """SELECT 1 FROM jobs j JOIN doc_heads h USING(tenant,kb_id,document_id)
               WHERE j.job_id=? AND j.owner=? AND j.state='running'
                 AND h.deleted=0 AND h.revision=j.revision""",
            (job["job_id"], job["owner"]),
        )
        if not active:
            return False
        now = time.time()
        if error is None and batch_result is not None:
            by_page: dict[int, dict] = {
                p: {"sources": [], "routing": [], "pending_visual": []}
                for p in page_numbers
            }
            for src in batch_result.get("sources", []):
                p = src["locator"]["page"]
                if p in by_page:
                    by_page[p]["sources"].append(src)
            for rt in batch_result.get("routing", []):
                p = rt.get("page")
                if p in by_page:
                    by_page[p]["routing"].append(rt)
            for pv in batch_result.get("pending_visual", []):
                p = pv.get("page")
                if p in by_page:
                    by_page[p]["pending_visual"].append(pv)
            for p, payload in by_page.items():
                s.execute(
                    """UPDATE job_page_checkpoints
                       SET status='completed', source_json=?, error=NULL, attempts=attempts+1, updated_at=?
                       WHERE job_id=? AND page_number=?""",
                    (json.dumps(payload, ensure_ascii=False), now, job["job_id"], p),
                )
        else:
            for p in page_numbers:
                s.execute(
                    """UPDATE job_page_checkpoints
                       SET status='failed', error=?, attempts=attempts+1, updated_at=?
                       WHERE job_id=? AND page_number=?""",
                    (error or "ocr_batch_failed", now, job["job_id"], p),
                )
        counts = s.one(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) AS completed
               FROM job_page_checkpoints WHERE job_id=?""",
            (job["job_id"],),
        )
        s.execute(
            """UPDATE job_checkpoints
               SET total_units=?, completed_units=?, updated_at=?
               WHERE job_id=?""",
            (
                counts["total"] or 0,
                counts["completed"] or 0,
                now,
                job["job_id"],
            ),
        )
        return True


def quota_limits(s, tenant: str, kb_id: str) -> dict:
    if installed(s):
        row = s.one(
            "SELECT max_active_jobs,max_documents,max_total_bytes FROM tenant_quotas WHERE tenant=? AND kb_id=?",
            (tenant, kb_id),
        )
        if row:
            return dict(row)
    return {
        "max_active_jobs": DEFAULT_MAX_ACTIVE_JOBS,
        "max_documents": DEFAULT_MAX_DOCUMENTS,
        "max_total_bytes": DEFAULT_MAX_TOTAL_BYTES,
    }


def quota_usage(s, tenant: str, kb_id: str) -> dict:
    active_jobs = s.one(
        "SELECT COUNT(*) AS c FROM jobs WHERE tenant=? AND kb_id=? AND state IN ('queued','running')",
        (tenant, kb_id),
    )["c"]
    docs = s.one(
        "SELECT COUNT(*) AS c FROM doc_heads WHERE tenant=? AND kb_id=? AND deleted=0",
        (tenant, kb_id),
    )["c"]
    total_bytes = s.one(
        """SELECT COALESCE(SUM(v.size_bytes), 0) AS total
           FROM doc_versions v JOIN doc_heads h USING(tenant,kb_id,document_id)
           WHERE v.tenant=? AND v.kb_id=? AND h.deleted=0 AND v.revision=h.revision""",
        (tenant, kb_id),
    )["total"]
    return {
        "active_jobs": int(active_jobs),
        "documents": int(docs),
        "total_bytes": int(total_bytes),
    }


def check_quota(s, tenant: str, kb_id: str, new_bytes: int, *, is_new_doc: bool):
    if not installed(s):
        return
    limits = quota_limits(s, tenant, kb_id)
    usage = quota_usage(s, tenant, kb_id)
    if usage["active_jobs"] >= limits["max_active_jobs"]:
        raise Problem(429, "concurrency_limit_exceeded")
    if is_new_doc and usage["documents"] >= limits["max_documents"]:
        raise Problem(429, "quota_exceeded")
    if usage["total_bytes"] + new_bytes > limits["max_total_bytes"]:
        raise Problem(429, "quota_exceeded")


def describe_job(s, row, now: float | None = None) -> dict:
    now = now if now is not None else time.time()
    cp = None
    pages = None
    if installed(s):
        cp = s.one("SELECT * FROM job_checkpoints WHERE job_id=?", (row["job_id"],))
        p_row = s.one(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) AS completed,
                      SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) AS failed,
                      SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END) AS pending
               FROM job_page_checkpoints WHERE job_id=?""",
            (row["job_id"],),
        )
        if p_row and p_row["total"]:
            pages = {
                "total": int(p_row["total"]),
                "completed": int(p_row["completed"] or 0),
                "failed": int(p_row["failed"] or 0),
                "pending": int(p_row["pending"] or 0),
            }
    cancel_requested = bool(cp and cp["cancel_requested"] == 1)
    cancelled = (row["state"] == "failed" and row["error"] == "cancelled_by_user") or (
        cancel_requested and row["state"] in {"failed", "superseded"}
    )
    state = "cancelled" if cancelled else row["state"]
    started_at = (cp["started_at"] if cp and cp["started_at"] else row["created"])
    updated_at = (cp["updated_at"] if cp else row["created"])
    elapsed = (
        round(max(0.0, (now if state in {"queued", "running"} else updated_at) - started_at), 3)
        if started_at
        else 0.0
    )
    stage = (cp["stage"] if cp else state)
    if cancelled:
        stage = "cancelled"
    return {
        "stage": stage,
        "total_units": cp["total_units"] if cp else None,
        "completed_units": int(cp["completed_units"]) if cp else 0,
        "cancel_requested": cancel_requested,
        "started_at": started_at,
        "updated_at": updated_at,
        "elapsed_seconds": elapsed,
        "can_cancel": row["state"] in {"queued", "running"} and not cancel_requested,
        "can_retry": state in {"failed", "cancelled"},
        "pages": pages,
        "effective_state": state,
    }
