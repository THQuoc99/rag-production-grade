"""Owner-run additive review schema. No application startup migration or data backfill."""

import os
from app.db.native_text import migrate as migrate_native
from app.db.knowledge_membership import migrate as migrate_members
from app.db.knowledge import database

SCOPE = "tenant,kb_id,document_id,revision"
BASE = "tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL"
TABLES = {
    "review_meta",
    "review_tenants",
    "review_revisions",
    "review_approvals",
    "review_states",
    "review_events",
    "review_sources",
    "review_chunks",
    "review_index_heads",
    "review_publications",
    "review_citations",
    "review_policies",
    "review_policy_history",
    "review_actions",
    "review_audit",
}


def installed(s):
    if s.pg:
        return bool(s.one("SELECT to_regclass('public.review_meta') AS name")["name"])
    return bool(s.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='review_meta'"))


def enabled(s, tenant):
    return installed(s) and bool(s.one("SELECT 1 FROM review_tenants WHERE tenant=?", (tenant,)))


def migrate(db):
    migrate_native(db)
    migrate_members(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407608)")
        if installed(s):
            return
        s.execute("CREATE TABLE review_meta(version INTEGER PRIMARY KEY CHECK(version=1))")
        s.execute(
            "CREATE TABLE review_tenants(tenant TEXT PRIMARY KEY,created DOUBLE PRECISION NOT NULL)"
        )
        s.execute(
            f"""CREATE TABLE review_revisions({BASE},content_revision INTEGER NOT NULL CHECK(content_revision>0),
            payload_json TEXT NOT NULL,payload_hash TEXT NOT NULL,author TEXT NOT NULL,reason TEXT NOT NULL,
            created DOUBLE PRECISION NOT NULL,PRIMARY KEY({SCOPE},content_revision),
            FOREIGN KEY({SCOPE}) REFERENCES doc_versions ON DELETE CASCADE)"""
        )
        s.execute(f"""CREATE TABLE review_approvals({BASE},content_revision INTEGER NOT NULL,
            policy_token TEXT NOT NULL,payload_hash TEXT NOT NULL,approved_by TEXT NOT NULL,
            approved_at DOUBLE PRECISION NOT NULL,PRIMARY KEY({SCOPE},content_revision,policy_token),
            FOREIGN KEY({SCOPE},content_revision) REFERENCES review_revisions ON DELETE CASCADE)""")
        s.execute(
            f"""CREATE TABLE review_states({BASE},draft_revision INTEGER NOT NULL CHECK(draft_revision>0),
            approved_revision INTEGER,approved_policy_token TEXT,
            review_status TEXT NOT NULL CHECK(review_status IN ('needs_review','in_review','human_approved','rejected')),
            updated DOUBLE PRECISION NOT NULL,PRIMARY KEY({SCOPE}),
            CHECK((approved_revision IS NULL)=(approved_policy_token IS NULL)),
            FOREIGN KEY({SCOPE}) REFERENCES doc_versions ON DELETE CASCADE,
            FOREIGN KEY({SCOPE},draft_revision) REFERENCES review_revisions,
            FOREIGN KEY({SCOPE},approved_revision,approved_policy_token) REFERENCES review_approvals)"""
        )
        s.execute(
            f"""CREATE TABLE review_events({BASE},event_id TEXT PRIMARY KEY,content_revision INTEGER NOT NULL,
            policy_token TEXT NOT NULL,state TEXT NOT NULL CHECK(state IN ('queued','running','ready','failed','cancelled')),
            owner TEXT,attempts INTEGER NOT NULL DEFAULT 0,wake_at DOUBLE PRECISION NOT NULL,
            error TEXT,created DOUBLE PRECISION NOT NULL,
            UNIQUE({SCOPE},content_revision,policy_token),
            FOREIGN KEY({SCOPE},content_revision,policy_token) REFERENCES review_approvals ON DELETE CASCADE)"""
        )
        s.execute(
            "CREATE INDEX review_due ON review_events(wake_at,event_id) WHERE state IN ('queued','running')"
        )
        s.execute(
            f"""CREATE TABLE review_sources({BASE},content_revision INTEGER NOT NULL,source_id TEXT NOT NULL,
            original_block_id TEXT NOT NULL,source_text TEXT NOT NULL,locator_json TEXT NOT NULL,
            PRIMARY KEY({SCOPE},content_revision,source_id),
            FOREIGN KEY({SCOPE},content_revision) REFERENCES review_revisions ON DELETE CASCADE)"""
        )
        vector = "vector" if s.pg else "BLOB"
        s.execute(
            f"""CREATE TABLE review_chunks({BASE},content_revision INTEGER NOT NULL,policy_token TEXT NOT NULL,
            profile TEXT NOT NULL,position INTEGER NOT NULL,chunk_id TEXT UNIQUE NOT NULL,source_id TEXT NOT NULL,
            start_pos INTEGER NOT NULL,end_pos INTEGER NOT NULL CHECK(end_pos>start_pos),
            body TEXT NOT NULL,terms TEXT NOT NULL,embedding {vector} NOT NULL,locator_json TEXT NOT NULL,
            PRIMARY KEY({SCOPE},content_revision,policy_token,profile,position),
            FOREIGN KEY({SCOPE},content_revision,policy_token) REFERENCES review_approvals ON DELETE CASCADE,
            FOREIGN KEY({SCOPE},content_revision,source_id) REFERENCES review_sources ON DELETE CASCADE)"""
        )
        s.execute(
            f"""CREATE TABLE review_index_heads({BASE},content_revision INTEGER NOT NULL,
            policy_token TEXT NOT NULL,profile TEXT NOT NULL,dimensions INTEGER NOT NULL CHECK(dimensions>0),
            chunk_count INTEGER NOT NULL CHECK(chunk_count>0),new_vectors INTEGER NOT NULL,reused_vectors INTEGER NOT NULL,
            activated DOUBLE PRECISION NOT NULL,PRIMARY KEY({SCOPE}),
            FOREIGN KEY({SCOPE},content_revision,policy_token) REFERENCES review_approvals ON DELETE CASCADE)"""
        )
        s.execute(
            f"""CREATE TABLE review_publications({BASE},slug TEXT NOT NULL,content_revision INTEGER NOT NULL,
            policy_token TEXT NOT NULL,PRIMARY KEY(tenant,slug,document_id,revision),
            FOREIGN KEY(tenant,slug,document_id,revision) REFERENCES publications ON DELETE CASCADE,
            FOREIGN KEY({SCOPE},content_revision,policy_token) REFERENCES review_approvals ON DELETE CASCADE)"""
        )
        s.execute(f"""CREATE TABLE review_citations({BASE},ref TEXT PRIMARY KEY,slug TEXT NOT NULL,
            chunk_id TEXT NOT NULL,expires BIGINT NOT NULL,
            FOREIGN KEY(chunk_id) REFERENCES review_chunks(chunk_id) ON DELETE CASCADE,
            FOREIGN KEY(tenant,slug,document_id,revision) REFERENCES publications ON DELETE CASCADE)""")
        s.execute(
            """CREATE TABLE review_policies(tenant TEXT NOT NULL,scope TEXT NOT NULL
            CHECK(scope IN ('organization','workspace','kb','type','document')),
            scope_id TEXT NOT NULL,kb_id TEXT,mode TEXT NOT NULL CHECK(mode IN ('automatic','smart_review','mandatory')),
            mandatory INTEGER NOT NULL CHECK(mandatory IN (0,1)),version INTEGER NOT NULL CHECK(version>0),
            updated_by TEXT NOT NULL,updated DOUBLE PRECISION NOT NULL,PRIMARY KEY(tenant,scope,scope_id))"""
        )
        s.execute("""CREATE TABLE review_policy_history(tenant TEXT NOT NULL,scope TEXT NOT NULL,
            scope_id TEXT NOT NULL,kb_id TEXT,version INTEGER NOT NULL,mode TEXT NOT NULL,
            mandatory INTEGER NOT NULL,actor TEXT NOT NULL,reason TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,
            PRIMARY KEY(tenant,scope,scope_id,version))""")
        s.execute(
            """CREATE TABLE review_actions(tenant TEXT NOT NULL,user_id TEXT NOT NULL,request_key TEXT NOT NULL,
            fingerprint TEXT NOT NULL,response_json TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,
            PRIMARY KEY(tenant,user_id,request_key))"""
        )
        s.execute(
            f"""CREATE TABLE review_audit({BASE},event_id TEXT PRIMARY KEY,content_revision INTEGER,
            actor TEXT NOT NULL,action TEXT NOT NULL,reason TEXT NOT NULL,payload_hash TEXT,
            created DOUBLE PRECISION NOT NULL)"""
        )
        s.execute(
            "CREATE INDEX review_audit_scope ON review_audit(tenant,kb_id,document_id,revision,created,event_id)"
        )
        s.execute(
            "ALTER TABLE doc_heads ADD COLUMN review_suspended INTEGER NOT NULL DEFAULT 0 CHECK(review_suspended IN (0,1))"
        )
        if s.pg:
            permissions(s)
        else:
            for table in (
                "review_revisions",
                "review_approvals",
                "review_audit",
                "review_actions",
                "review_sources",
                "review_policy_history",
            ):
                s.execute(f"""CREATE TRIGGER {table}_immutable BEFORE UPDATE ON {table}
                    BEGIN SELECT RAISE(ABORT,'immutable review record'); END""")
        s.execute("INSERT INTO review_meta VALUES(1)")


def enable(db, tenant):
    """Owner explicitly enrolls a staging tenant. Existing versions are not silently approved."""
    import time

    with db.session(write=True) as s:
        if not installed(s):
            raise RuntimeError("Migrate review first")
        if not s.one("SELECT 1 FROM kbs WHERE tenant=?", (tenant,)):
            raise ValueError("Unknown tenant")
        s.execute(
            "INSERT INTO review_tenants VALUES (?,?) ON CONFLICT DO NOTHING", (tenant, time.time())
        )


def permissions(s):
    s.execute("""CREATE FUNCTION public.docs_review_access(t TEXT,k TEXT,d TEXT,management BOOLEAN)
        RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,public AS $f$
        SELECT (d IS NULL OR EXISTS(SELECT 1 FROM public.doc_heads h
                WHERE h.tenant=t AND h.document_id=d AND h.deleted=0))
        AND (EXISTS(SELECT 1 FROM public.sessions se
            JOIN public.members m USING(tenant,user_id)
            JOIN public.kb_grants g USING(tenant,user_id)
            WHERE se.token_hash=current_setting('docs.session',true) AND se.expires>extract(epoch FROM statement_timestamp())
            AND m.enabled=1 AND g.tenant=t AND (k IS NULL OR g.kb_id=k)
            AND ((management AND g.can_manage=1) OR (NOT management AND (g.can_manage=1 OR g.can_read=1))))
        OR (NOT management AND EXISTS(SELECT 1 FROM public.sites st JOIN public.site_kbs sk USING(tenant,slug)
            WHERE st.slug=current_setting('docs.site',true) AND st.enabled=1 AND st.tenant=t
            AND (k IS NULL OR sk.kb_id=k) AND (d IS NULL OR EXISTS(
                SELECT 1 FROM public.publications p WHERE p.tenant=t AND p.slug=st.slug AND p.kb_id=k
                AND p.document_id=d AND p.revoked_at IS NULL)))))
        $f$""")
    s.execute("REVOKE ALL ON FUNCTION public.docs_review_access(TEXT,TEXT,TEXT,BOOLEAN) FROM PUBLIC")
    s.execute(
        "GRANT EXECUTE ON FUNCTION public.docs_review_access(TEXT,TEXT,TEXT,BOOLEAN) TO documents_api"
    )
    s.execute("GRANT SELECT ON review_meta TO documents_api,documents_worker")
    read_only = {"review_index_heads", "review_chunks", "review_publications", "review_citations"}
    for table in sorted(TABLES - {"review_meta"}):
        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        s.execute(f"CREATE POLICY worker_read ON {table} FOR SELECT TO documents_worker USING(true)")
        if table == "review_actions":
            condition = """EXISTS(SELECT 1 FROM sessions se WHERE se.tenant=review_actions.tenant
                AND se.user_id=review_actions.user_id)"""
        elif table == "review_tenants":
            condition = "public.docs_review_access(tenant,NULL,NULL,false)"
        elif table in {"review_policies", "review_policy_history"}:
            condition = "public.docs_review_access(tenant,kb_id,CASE WHEN scope='document' THEN scope_id ELSE NULL END,false)"
        else:
            condition = f"public.docs_review_access(tenant,kb_id,document_id,{'false' if table in read_only else 'true'})"
        s.execute(f"CREATE POLICY api_read ON {table} FOR SELECT TO documents_api USING({condition})")
        s.execute(f"GRANT SELECT ON {table} TO documents_api,documents_worker")
    for table in (
        "review_revisions",
        "review_approvals",
        "review_states",
        "review_audit",
        "review_events",
        "review_publications",
    ):
        condition = "public.docs_review_access(tenant,kb_id,document_id,true)"
        s.execute(f"GRANT INSERT ON {table} TO documents_api")
        s.execute(
            f"CREATE POLICY api_insert ON {table} FOR INSERT TO documents_api WITH CHECK({condition})"
        )
    for table in ("review_states", "review_publications", "review_events"):
        s.execute(f"GRANT UPDATE ON {table} TO documents_api")
        s.execute(f"""CREATE POLICY api_update ON {table} FOR UPDATE TO documents_api
                    USING(public.docs_review_access(tenant,kb_id,document_id,true))""")
    s.execute("GRANT UPDATE(review_suspended) ON doc_heads TO documents_api")
    for table in ("review_actions", "review_citations"):
        condition = (
            "EXISTS(SELECT 1 FROM sessions se WHERE se.tenant=review_actions.tenant AND se.user_id=review_actions.user_id)"
            if table == "review_actions"
            else "public.docs_review_access(tenant,kb_id,document_id,false)"
        )
        s.execute(f"GRANT INSERT ON {table} TO documents_api")
        s.execute(
            f"CREATE POLICY api_insert ON {table} FOR INSERT TO documents_api WITH CHECK({condition})"
        )
    condition = """(kb_id IS NOT NULL AND public.docs_review_access(tenant,kb_id,
        CASE WHEN scope='document' THEN scope_id ELSE NULL END,true)) OR public.docs_access_manager(tenant)"""
    s.execute("GRANT INSERT,UPDATE ON review_policies TO documents_api")
    s.execute(
        f"CREATE POLICY policy_insert ON review_policies FOR INSERT TO documents_api WITH CHECK({condition})"
    )
    s.execute(
        f"CREATE POLICY policy_update ON review_policies FOR UPDATE TO documents_api USING({condition})"
    )
    s.execute("GRANT INSERT ON review_policy_history TO documents_api")
    s.execute(
        f"CREATE POLICY history_insert ON review_policy_history FOR INSERT TO documents_api WITH CHECK({condition})"
    )
    for table in (
        "review_revisions",
        "review_states",
        "review_audit",
        "review_sources",
        "review_chunks",
        "review_index_heads",
    ):
        s.execute(f"GRANT INSERT ON {table} TO documents_worker")
        check = "content_revision=1 AND author='machine'" if table == "review_revisions" else "true"
        s.execute(
            f"CREATE POLICY worker_insert ON {table} FOR INSERT TO documents_worker WITH CHECK({check})"
        )
    for table in ("review_events", "review_index_heads"):
        s.execute(f"GRANT UPDATE ON {table} TO documents_worker")
        s.execute(f"CREATE POLICY worker_update ON {table} FOR UPDATE TO documents_worker USING(true)")


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--tenant")
    args = p.parse_args()
    db = database(os.environ["DOCUMENTS_DATABASE"])
    migrate(db)
    if args.tenant:
        enable(db, args.tenant)
