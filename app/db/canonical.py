"""Owner-run additive immutable canonical snapshot storage for Documents."""

import os
from app.db.document_formats import migrate as migrate_formats
from app.db.knowledge import database


def installed(s):
    if s.pg:
        return bool(s.one("SELECT to_regclass('public.canonical_documents') AS name")["name"])
    return bool(s.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='canonical_documents'"))


def migrate(db):
    migrate_formats(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407606)")
        if installed(s):
            return
        s.execute("""CREATE TABLE canonical_documents(
            tenant TEXT NOT NULL,kb_id TEXT NOT NULL,document_id TEXT NOT NULL,revision INTEGER NOT NULL,
            schema_version TEXT NOT NULL CHECK(schema_version='1.0'),payload_json TEXT NOT NULL,
            PRIMARY KEY(tenant,kb_id,document_id,revision),
            FOREIGN KEY(tenant,kb_id,document_id,revision) REFERENCES doc_versions ON DELETE CASCADE)""")
        if s.pg:
            s.execute("ALTER TABLE canonical_documents ENABLE ROW LEVEL SECURITY")
            s.execute("GRANT SELECT,INSERT,DELETE ON canonical_documents TO documents_worker")
            s.execute("CREATE POLICY worker ON canonical_documents TO documents_worker USING(true)")
            s.execute("GRANT SELECT ON canonical_documents TO documents_api")
            s.execute("""CREATE POLICY visible ON canonical_documents FOR SELECT TO documents_api USING(
                EXISTS(SELECT 1 FROM doc_versions v WHERE
                    (v.tenant,v.kb_id,v.document_id,v.revision)=
                    (canonical_documents.tenant,canonical_documents.kb_id,
                     canonical_documents.document_id,canonical_documents.revision))
                AND EXISTS(SELECT 1 FROM kb_grants g WHERE g.tenant=canonical_documents.tenant
                    AND g.kb_id=canonical_documents.kb_id AND g.can_manage=1))""")


if __name__ == "__main__":
    migrate(database(os.environ["DOCUMENTS_DATABASE"]))
