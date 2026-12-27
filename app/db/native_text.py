"""Owner-run additive text-decoding metadata; existing revisions remain untouched."""

import os
from app.db.canonical import migrate as migrate_canonical
from app.db.knowledge import database


def installed(s):
    if s.pg:
        return bool(s.one("SELECT to_regclass('public.native_text_meta') AS name")["name"])
    return bool(s.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='native_text_meta'"))


def migrate(db):
    migrate_canonical(db)
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT pg_advisory_xact_lock(407607)")
        if installed(s):
            return
        s.execute("""ALTER TABLE doc_versions ADD COLUMN text_encoding TEXT
            CHECK(text_encoding IN ('utf-8','utf-16le','utf-16be','windows-1258'))""")
        s.execute("CREATE TABLE native_text_meta(version INTEGER PRIMARY KEY CHECK(version=1))")
        s.execute("INSERT INTO native_text_meta VALUES(1)")
        if s.pg:
            s.execute("GRANT SELECT ON native_text_meta TO documents_api,documents_worker")


if __name__ == "__main__":
    migrate(database(os.environ["DOCUMENTS_DATABASE"]))
