"""Owner-run additive schema for canonical sources, locators and scoped vector reuse."""

import os

from app.db.ingestion import migrate as migrate_ingestion
from app.db.knowledge import database

TABLES = {
    "format_meta",
    "source_units",
    "chunk_evidence",
    "ingestion_reports",
    "vector_reuse",
    "document_assets",
}


def installed(s):
    if s.pg:
        return bool(s.one("SELECT to_regclass('public.format_meta') AS name")["name"])
    return bool(
        s.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='format_meta'")
    )


def _install_document_assets(s):
    s.execute(
        """CREATE TABLE IF NOT EXISTS document_assets(
        tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL,
        asset_id TEXT NOT NULL,role TEXT NOT NULL CHECK(role='derived'),
        format TEXT NOT NULL CHECK(format='docx'),sha256 TEXT NOT NULL,
        size_bytes INTEGER NOT NULL CHECK(size_bytes BETWEEN 1 AND 6291456),
        storage_profile_id TEXT NOT NULL,bucket TEXT NOT NULL,object_key TEXT NOT NULL UNIQUE,
        conversion_profile TEXT NOT NULL,warnings_json TEXT NOT NULL,
        PRIMARY KEY(tenant,kb_id,document_id,revision,asset_id),
        FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)"""
    )
    if not s.pg:
        return
    s.execute("ALTER TABLE document_assets ENABLE ROW LEVEL SECURITY")
    s.execute("GRANT SELECT,INSERT,DELETE ON document_assets TO documents_worker")
    s.execute("GRANT SELECT ON document_assets TO documents_api")
    if not s.one(
        "SELECT 1 FROM pg_policies WHERE schemaname=current_schema() "
        "AND tablename='document_assets' AND policyname='document_assets_worker'"
    ):
        s.execute(
            "CREATE POLICY document_assets_worker ON document_assets TO documents_worker "
            "USING(true) WITH CHECK(true)"
        )
    if not s.one(
        "SELECT 1 FROM pg_policies WHERE schemaname=current_schema() "
        "AND tablename='document_assets' AND policyname='document_assets_visible'"
    ):
        s.execute(
            """CREATE POLICY document_assets_visible ON document_assets FOR SELECT TO documents_api
            USING(EXISTS(SELECT 1 FROM doc_versions v WHERE
                (v.tenant,v.kb_id,v.document_id,v.revision)=
                (document_assets.tenant,document_assets.kb_id,document_assets.document_id,
                 document_assets.revision) AND v.object_key IS NOT NULL))"""
        )


def migrate(db):
    # Add the new table before the base schema verifier compares an older installed format schema.
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407605)")
        if installed(s):
            _install_document_assets(s)
    migrate_ingestion(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407605)")
        if installed(s):
            _install_document_assets(s)
            return
        s.execute(
            "CREATE TABLE format_meta(version INTEGER PRIMARY KEY CHECK(version=1))"
        )
        s.execute(
            """CREATE TABLE source_units(
            tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL,
            source_id TEXT NOT NULL,source_text TEXT NOT NULL,locator_json TEXT NOT NULL,
            PRIMARY KEY(tenant,kb_id,document_id,revision,source_id),
            FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)"""
        )
        s.execute(
            """CREATE TABLE chunk_evidence(
            chunk_id TEXT PRIMARY KEY REFERENCES doc_chunks(chunk_id) ON DELETE CASCADE,
            tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL,
            source_id TEXT NOT NULL,locator_json TEXT NOT NULL,parent_id TEXT NOT NULL,input_sha TEXT NOT NULL,
            FOREIGN KEY(tenant,kb_id,document_id,revision,source_id) REFERENCES source_units ON DELETE CASCADE)"""
        )
        s.execute(
            """CREATE TABLE ingestion_reports(
            tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL,
            reader TEXT NOT NULL,format TEXT NOT NULL,source_count INTEGER NOT NULL,chunk_count INTEGER NOT NULL,
            new_vectors INTEGER NOT NULL,reused_vectors INTEGER NOT NULL,
            PRIMARY KEY(tenant,kb_id,document_id,revision),
            FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)"""
        )
        s.execute(
            """CREATE TABLE vector_reuse(
            tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,
            profile TEXT NOT NULL,input_sha TEXT NOT NULL,vector_json TEXT NOT NULL,
            PRIMARY KEY(tenant,kb_id,document_id,profile,input_sha),
            FOREIGN KEY(tenant,kb_id,document_id) REFERENCES doc_heads(tenant,kb_id,document_id))"""
        )
        if s.pg:
            s.execute(
                """CREATE POLICY events_internal ON query_events FOR INSERT TO documents_api
                WITH CHECK (EXISTS (SELECT 1 FROM sessions t WHERE t.tenant=query_events.tenant))"""
            )
            s.execute("GRANT SELECT ON format_meta TO documents_api,documents_worker")
            for table in TABLES - {"format_meta", "document_assets"}:
                s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
                s.execute(f"GRANT SELECT,INSERT,DELETE ON {table} TO documents_worker")
                s.execute(
                    f"CREATE POLICY worker ON {table} TO documents_worker USING(true)"
                )
                if table == "vector_reuse":
                    continue
                s.execute(f"GRANT SELECT ON {table} TO documents_api")
                if table == "chunk_evidence":
                    predicate = "EXISTS (SELECT 1 FROM doc_chunks c WHERE c.chunk_id=chunk_evidence.chunk_id)"
                else:
                    predicate = f"""EXISTS (SELECT 1 FROM doc_versions v
                        WHERE (v.tenant,v.kb_id,v.document_id,v.revision)=
                        ({table}.tenant,{table}.kb_id,{table}.document_id,{table}.revision))"""
                s.execute(
                    f"CREATE POLICY visible ON {table} FOR SELECT TO documents_api USING({predicate})"
                )
        s.execute("INSERT INTO format_meta VALUES (1)")
        _install_document_assets(s)


def evidence(s, chunk_id):
    if not installed(s):
        return None
    row = s.one("SELECT locator_json FROM chunk_evidence WHERE chunk_id=?", (chunk_id,))
    if row:
        import json

        return json.loads(row["locator_json"])
    return None


if __name__ == "__main__":
    migrate(database(os.environ["DOCUMENTS_DATABASE"]))
