"""Additive Documents migration. Run as schema owner, never in the API process."""

import os
from uuid import uuid4

from app.db.database import Database
from app.db.knowledge import database
from app.db.knowledge import migrate as migrate_access

DDL = (
    "CREATE TABLE ingestion_meta (version INTEGER PRIMARY KEY CHECK(version=1), storage_namespace TEXT NOT NULL)",
    """CREATE TABLE doc_heads (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, document_id TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK(revision>0), deleted INTEGER NOT NULL DEFAULT 0 CHECK(deleted IN (0,1)),
        PRIMARY KEY(tenant,document_id), UNIQUE(tenant,kb_id,document_id),
        FOREIGN KEY(tenant,kb_id) REFERENCES kbs)""",
    """CREATE TABLE jobs (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
        job_id TEXT PRIMARY KEY NOT NULL, operation TEXT NOT NULL CHECK(operation IN ('index','purge')),
        user_id TEXT NOT NULL, request_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('queued','running','ready','failed','superseded')),
        owner TEXT, attempts INTEGER NOT NULL DEFAULT 0, wake_at DOUBLE PRECISION NOT NULL, error TEXT,
        created DOUBLE PRECISION NOT NULL,
        UNIQUE(tenant,kb_id,user_id,request_key),
        UNIQUE(tenant,kb_id,document_id,revision,operation),
        FOREIGN KEY(tenant,kb_id,document_id) REFERENCES doc_heads(tenant,kb_id,document_id))""",
    "CREATE INDEX jobs_due ON jobs(wake_at,job_id) WHERE state IN ('queued','running')",
    """CREATE TABLE doc_versions (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
        domain_id TEXT NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL, groups_json TEXT NOT NULL,
        valid_from TEXT NOT NULL, valid_to TEXT, reason TEXT, filename TEXT NOT NULL,
        size_bytes INTEGER NOT NULL CHECK(size_bytes BETWEEN 1 AND 6291456),
        sha256 TEXT NOT NULL, storage_profile_id TEXT NOT NULL, bucket TEXT NOT NULL,
        quarantine TEXT NOT NULL UNIQUE, object_key TEXT UNIQUE, media_type TEXT NOT NULL,
        PRIMARY KEY(tenant,kb_id,document_id,revision),
        FOREIGN KEY(tenant,kb_id,document_id) REFERENCES doc_heads(tenant,kb_id,document_id),
        FOREIGN KEY(tenant,kb_id,domain_id) REFERENCES domains)""",
    "CREATE INDEX version_domains ON doc_versions(tenant,kb_id,domain_id)",
    """CREATE TABLE doc_chunks (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
        position INTEGER NOT NULL, chunk_id TEXT NOT NULL UNIQUE, start_pos INTEGER NOT NULL,
        end_pos INTEGER NOT NULL CHECK(end_pos>start_pos), body TEXT NOT NULL, terms TEXT NOT NULL,
        profile TEXT NOT NULL, embedding VECTOR_TYPE NOT NULL,
        PRIMARY KEY(tenant,kb_id,document_id,revision,position),
        FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)""",
    """CREATE TABLE file_audit (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
        user_id TEXT NOT NULL, request_id TEXT PRIMARY KEY NOT NULL, accessed DOUBLE PRECISION NOT NULL)""",
    """CREATE TABLE publications (
        tenant TEXT NOT NULL, slug TEXT NOT NULL, kb_id TEXT NOT NULL,
        document_id TEXT NOT NULL, revision INTEGER NOT NULL, display_title TEXT NOT NULL,
        published_by TEXT NOT NULL, published_at DOUBLE PRECISION NOT NULL,
        revoked_at DOUBLE PRECISION,
        PRIMARY KEY(tenant,slug,document_id,revision),
        FOREIGN KEY(tenant,slug,kb_id) REFERENCES site_kbs(tenant,slug,kb_id),
        FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)""",
    "CREATE INDEX publications_site ON publications(tenant,slug,revoked_at)",
    """CREATE TABLE public_citations (
        ref TEXT PRIMARY KEY NOT NULL, tenant TEXT NOT NULL, slug TEXT NOT NULL,
        kb_id TEXT NOT NULL, document_id TEXT NOT NULL, revision INTEGER NOT NULL,
        chunk_id TEXT NOT NULL, expires BIGINT NOT NULL,
        FOREIGN KEY(tenant,slug,document_id,revision) REFERENCES publications ON DELETE CASCADE,
        FOREIGN KEY(chunk_id) REFERENCES doc_chunks(chunk_id) ON DELETE CASCADE)""",
    """CREATE TABLE query_events (
        request_id TEXT PRIMARY KEY NOT NULL, tenant TEXT NOT NULL, kb_id TEXT NOT NULL,
        channel TEXT NOT NULL CHECK(channel IN ('internal','public')),
        status TEXT NOT NULL CHECK(status IN ('answered','partial','insufficient_evidence','error')),
        http_status INTEGER NOT NULL, created_day TEXT NOT NULL, created_at DOUBLE PRECISION NOT NULL)""",
    "CREATE INDEX query_events_scope ON query_events(tenant,kb_id,channel,created_day)",
    """CREATE TABLE evaluation_runs (
        run_id TEXT PRIMARY KEY NOT NULL, tenant TEXT NOT NULL, kb_id TEXT,
        config_name TEXT NOT NULL, group_name TEXT NOT NULL,
        sample_count INTEGER NOT NULL CHECK(sample_count >= 0),
        score DOUBLE PRECISION, measured_at DOUBLE PRECISION NOT NULL)""",
)

TABLES = {sql.split()[2] for sql in DDL if sql.startswith("CREATE TABLE")}


def permissions(s):
    s.execute("GRANT SELECT ON ingestion_meta TO documents_api,documents_worker")
    for table in sorted(TABLES - {"ingestion_meta"}):
        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        if table in {"publications", "public_citations", "query_events", "evaluation_runs"}:
            continue
        visible = ""
        if table in {"doc_versions", "doc_chunks"}:
            visible = f""" AND EXISTS (SELECT FROM doc_heads h WHERE h.deleted=0
                AND (h.tenant,h.kb_id,h.document_id)=({table}.tenant,{table}.kb_id,{table}.document_id))"""
        extra = ""
        if table in {"doc_heads", "doc_versions", "doc_chunks"}:
            extra = f""" OR EXISTS (SELECT FROM kb_grants g WHERE g.can_read=1
                AND (g.tenant,g.kb_id)=({table}.tenant,{table}.kb_id){visible})
                OR EXISTS (SELECT FROM publications p JOIN sites st USING(tenant,slug)
                WHERE p.revoked_at IS NULL
                AND (p.tenant,p.kb_id,p.document_id)=({table}.tenant,{table}.kb_id,{table}.document_id){visible})"""
        s.execute(f"""CREATE POLICY it ON {table} TO documents_api USING (
            EXISTS (SELECT FROM kb_grants g WHERE g.can_manage=1
                    AND (g.tenant,g.kb_id)=({table}.tenant,{table}.kb_id){visible}){extra})""")
        if table != "file_audit":
            s.execute(f"CREATE POLICY processor ON {table} TO documents_worker USING (true)")
    _publication_policies(s)
    s.execute("GRANT SELECT,INSERT ON doc_heads,jobs,doc_versions TO documents_api")
    s.execute("GRANT UPDATE (revision,deleted) ON doc_heads TO documents_api")
    s.execute("GRANT UPDATE (state,owner) ON jobs TO documents_api")
    s.execute("GRANT SELECT ON doc_chunks TO documents_api")
    s.execute("GRANT INSERT ON file_audit TO documents_api")
    s.execute("GRANT SELECT ON doc_heads,jobs,doc_versions,doc_chunks TO documents_worker")
    # SELECT FOR UPDATE requires at least one column-level UPDATE permission.
    s.execute("GRANT UPDATE (revision) ON doc_heads TO documents_worker")
    s.execute("GRANT UPDATE (state,owner,wake_at,attempts,error) ON jobs TO documents_worker")
    s.execute("GRANT UPDATE (object_key,valid_to) ON doc_versions TO documents_worker")
    s.execute("GRANT DELETE ON doc_versions TO documents_worker")
    s.execute("GRANT INSERT ON doc_chunks TO documents_worker")


def _publication_policies(s):
    s.execute("""CREATE POLICY pub_api ON publications TO documents_api USING (
        EXISTS (SELECT FROM kb_grants g WHERE g.can_manage=1
                AND (g.tenant,g.kb_id)=(publications.tenant,publications.kb_id))
        OR EXISTS (SELECT FROM sites st WHERE (st.tenant,st.slug)=(publications.tenant,publications.slug)))""")
    s.execute("""CREATE POLICY pub_cite_api ON public_citations TO documents_api USING (
        EXISTS (SELECT FROM sites st WHERE (st.tenant,st.slug)=(public_citations.tenant,public_citations.slug)))""")
    s.execute("""CREATE POLICY events_api ON query_events TO documents_api USING (
        EXISTS (SELECT FROM members m JOIN sessions t USING(tenant,user_id)
                WHERE m.admin=1 AND m.tenant=query_events.tenant)
        OR EXISTS (SELECT FROM kb_grants g WHERE (g.tenant,g.kb_id)=(query_events.tenant,query_events.kb_id))
        OR EXISTS (SELECT FROM sites st WHERE st.tenant=query_events.tenant))""")
    s.execute("""CREATE POLICY evals_api ON evaluation_runs TO documents_api USING (
        EXISTS (SELECT FROM members m JOIN sessions t USING(tenant,user_id)
                WHERE m.admin=1 AND m.tenant=evaluation_runs.tenant))""")
    s.execute("GRANT SELECT,INSERT,UPDATE ON publications TO documents_api")
    s.execute("GRANT SELECT,INSERT ON public_citations TO documents_api")
    s.execute("GRANT SELECT,INSERT ON query_events TO documents_api")
    s.execute("GRANT SELECT ON evaluation_runs TO documents_api")
    s.execute("GRANT SELECT ON publications TO documents_worker")
    s.execute("CREATE POLICY pub_worker ON publications TO documents_worker USING (true)")


def migrate(db: Database):
    migrate_access(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407604)")
        exists = (
            s.one("SELECT to_regclass('ingestion_meta') IS NOT NULL AS present")["present"]
            if s.pg
            else s.one("SELECT name FROM sqlite_master WHERE name='ingestion_meta'")
        )
        if exists:
            if not s.one("SELECT 1 FROM ingestion_meta WHERE version=1"):
                raise RuntimeError("Unexpected ingestion schema")
            has_pub = (
                s.one("SELECT to_regclass('publications') IS NOT NULL AS present")["present"]
                if s.pg
                else s.one("SELECT name FROM sqlite_master WHERE name='publications'")
            )
            if not has_pub:
                for sql in DDL[-4:]:
                    s.execute(sql)
                if s.pg:
                    for table in ("doc_heads", "doc_versions", "doc_chunks"):
                        s.execute(f"DROP POLICY IF EXISTS it ON {table}")
                        visible = ""
                        if table in {"doc_versions", "doc_chunks"}:
                            visible = f""" AND EXISTS (SELECT FROM doc_heads h WHERE h.deleted=0
                                AND (h.tenant,h.kb_id,h.document_id)=({table}.tenant,{table}.kb_id,{table}.document_id))"""
                        s.execute(f"""CREATE POLICY it ON {table} TO documents_api USING (
                            EXISTS (SELECT FROM kb_grants g WHERE g.can_manage=1
                                    AND (g.tenant,g.kb_id)=({table}.tenant,{table}.kb_id){visible})
                            OR EXISTS (SELECT FROM kb_grants g WHERE g.can_read=1
                                    AND (g.tenant,g.kb_id)=({table}.tenant,{table}.kb_id){visible})
                            OR EXISTS (SELECT FROM publications p JOIN sites st USING(tenant,slug)
                                WHERE p.revoked_at IS NULL
                                AND (p.tenant,p.kb_id,p.document_id)=({table}.tenant,{table}.kb_id,{table}.document_id){visible}))""")
                    for table in ("publications", "public_citations"):
                        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
                    _publication_policies(s)
            return
        if s.pg:
            s.execute("CREATE EXTENSION IF NOT EXISTS vector")
        for sql in DDL:
            s.execute(sql.replace("VECTOR_TYPE", "vector(384)" if s.pg else "BLOB"))
        if s.pg:
            permissions(s)
        s.execute("INSERT INTO ingestion_meta VALUES (1,?)", (uuid4().hex,))


def storage_prefix(s, store):
    namespace = s.one("SELECT storage_namespace FROM ingestion_meta WHERE version=1")[
        "storage_namespace"
    ]
    return f"{store.profile}/{namespace}/tenants/"


def check(db: Database, *, worker=False):
    with db.session() as s:
        if not s.one("SELECT 1 FROM ingestion_meta WHERE version=1"):
            raise RuntimeError("Migrate ingestion first")
        if s.pg:
            role = "documents_worker" if worker else "documents_api"
            if not s.one(
                """SELECT 1 WHERE current_user=? AND row_security_active('doc_heads')
                      AND row_security_active('jobs') AND row_security_active('doc_chunks')
                      AND row_security_active('doc_versions') AND row_security_active('file_audit')""",
                (role,),
            ):
                raise RuntimeError("Expected restricted Documents role with RLS")


if __name__ == "__main__":
    migrate(database(os.environ["DOCUMENTS_DATABASE"]))
