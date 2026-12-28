"""Owner-run additive orchestration schema for durable checkpoints, page retries, and quotas."""

import os

from app.db.knowledge import database
from app.db.review import migrate as migrate_review

TABLES = {
    "orchestration_meta",
    "job_checkpoints",
    "job_page_checkpoints",
    "tenant_quotas",
}


def installed(s):
    if s.pg:
        return bool(
            s.one("SELECT to_regclass('public.orchestration_meta') AS name")["name"]
        )
    return bool(
        s.one(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='orchestration_meta'"
        )
    )


def migrate(db):
    migrate_review(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407616)")
        if installed(s):
            return
        s.execute(
            "CREATE TABLE orchestration_meta (version INTEGER PRIMARY KEY CHECK(version=1))"
        )
        s.execute("INSERT INTO orchestration_meta VALUES (1)")
        s.execute(
            """CREATE TABLE job_checkpoints (
                tenant TEXT NOT NULL,
                kb_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                job_id TEXT PRIMARY KEY NOT NULL,
                stage TEXT NOT NULL,
                total_units INTEGER,
                completed_units INTEGER NOT NULL DEFAULT 0,
                cancel_requested INTEGER NOT NULL DEFAULT 0 CHECK(cancel_requested IN (0,1)),
                started_at DOUBLE PRECISION,
                updated_at DOUBLE PRECISION NOT NULL,
                checkpoint_json TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY(job_id) REFERENCES jobs(job_id) ON DELETE CASCADE,
                FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions(tenant,kb_id,document_id,revision) ON DELETE CASCADE
            )"""
        )
        s.execute(
            "CREATE INDEX job_checkpoints_scope ON job_checkpoints(tenant,kb_id,document_id,revision)"
        )
        s.execute(
            """CREATE TABLE job_page_checkpoints (
                tenant TEXT NOT NULL,
                kb_id TEXT NOT NULL,
                document_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                job_id TEXT NOT NULL,
                page_number INTEGER NOT NULL CHECK(page_number >= 1),
                status TEXT NOT NULL CHECK(status IN ('pending','completed','failed')),
                source_json TEXT,
                error TEXT,
                attempts INTEGER NOT NULL DEFAULT 0,
                updated_at DOUBLE PRECISION NOT NULL,
                PRIMARY KEY(job_id, page_number),
                FOREIGN KEY(job_id) REFERENCES jobs(job_id) ON DELETE CASCADE
            )"""
        )
        s.execute(
            """CREATE TABLE tenant_quotas (
                tenant TEXT NOT NULL,
                kb_id TEXT NOT NULL,
                max_active_jobs INTEGER NOT NULL CHECK(max_active_jobs >= 1),
                max_documents INTEGER NOT NULL CHECK(max_documents >= 1),
                max_total_bytes BIGINT NOT NULL CHECK(max_total_bytes >= 1),
                updated_at DOUBLE PRECISION NOT NULL,
                PRIMARY KEY(tenant, kb_id),
                FOREIGN KEY(tenant, kb_id) REFERENCES kbs(tenant, kb_id) ON DELETE CASCADE
            )"""
        )
        if s.pg:
            _permissions(s)


def _permissions(s):
    s.execute("GRANT SELECT ON orchestration_meta TO documents_api,documents_worker")
    for table in ("job_checkpoints", "job_page_checkpoints", "tenant_quotas"):
        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        s.execute(
            f"""CREATE POLICY it ON {table} TO documents_api USING (
                EXISTS (SELECT FROM kb_grants g WHERE g.can_manage=1
                        AND (g.tenant,g.kb_id)=({table}.tenant,{table}.kb_id))
            )"""
        )
        s.execute(
            f"CREATE POLICY processor ON {table} TO documents_worker USING (true)"
        )
    s.execute(
        "GRANT SELECT,INSERT,UPDATE ON job_checkpoints,job_page_checkpoints TO documents_api"
    )
    s.execute("GRANT SELECT,INSERT,UPDATE ON tenant_quotas TO documents_api")
    s.execute(
        "GRANT SELECT,INSERT,UPDATE,DELETE ON job_checkpoints,job_page_checkpoints TO documents_worker"
    )
    s.execute("GRANT SELECT ON tenant_quotas TO documents_worker")


if __name__ == "__main__":
    migrate(database(os.environ.get("DOCUMENTS_DATABASE_URL")))
