"""Explicit bootstrap. Keep older migrations immutable when adding a version."""
from app.db.database import Database


def migrate(db: Database):
    if not db.pg:
        conn = db.connect()
        try:
            conn.execute("PRAGMA journal_mode=WAL")
        finally:
            conn.close()
    vector = f"vector({db.cfg.dimensions})" if db.pg else "BLOB"
    pk = "chunk_id TEXT PRIMARY KEY" if db.pg else "pk INTEGER PRIMARY KEY, chunk_id TEXT NOT NULL UNIQUE"
    with db.session(write=True) as s:
        if db.pg:
            s.execute("SELECT pg_advisory_xact_lock(407601)")
            s.execute("CREATE EXTENSION IF NOT EXISTS vector")
        s.execute("""CREATE TABLE IF NOT EXISTS schema_meta (
            id INTEGER PRIMARY KEY, version INTEGER NOT NULL, profile TEXT NOT NULL)""")
        meta = s.one("SELECT version, profile FROM schema_meta WHERE id=1")
        if meta:
            if meta["version"] != 1 or meta["profile"] != db.cfg.profile:
                raise RuntimeError("Do not mix embedding profiles. Use a fresh DB and re-index.")
            return
        statements = [
            """CREATE TABLE api_keys (
                key_id TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL, tenant TEXT NOT NULL,
                permission TEXT NOT NULL CHECK(permission IN ('reader','admin')),
                groups_json TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)""",
            """CREATE TABLE documents (
                tenant TEXT NOT NULL, document_id TEXT NOT NULL, revision BIGINT NOT NULL,
                title TEXT NOT NULL, collection TEXT NOT NULL, hash TEXT NOT NULL,
                valid_from TEXT, valid_to TEXT,
                state TEXT NOT NULL, updated DOUBLE PRECISION NOT NULL,
                PRIMARY KEY (tenant, document_id))""",
            """CREATE TABLE acl (
                tenant TEXT NOT NULL, document_id TEXT NOT NULL, group_name TEXT NOT NULL,
                PRIMARY KEY (tenant, document_id, group_name),
                FOREIGN KEY (tenant, document_id) REFERENCES documents ON DELETE CASCADE)""",
            """CREATE TABLE jobs (
                job_id TEXT PRIMARY KEY, tenant TEXT NOT NULL, document_id TEXT NOT NULL,
                revision BIGINT NOT NULL, state TEXT NOT NULL, payload TEXT,
                attempts INTEGER NOT NULL DEFAULT 0, wake_at DOUBLE PRECISION NOT NULL,
                owner TEXT, error TEXT,
                UNIQUE (tenant, document_id, revision),
                FOREIGN KEY (tenant, document_id) REFERENCES documents ON DELETE CASCADE)""",
            "CREATE INDEX job_wake ON jobs(state,wake_at)",
            f"""CREATE TABLE chunks (
                {pk}, tenant TEXT NOT NULL, document_id TEXT NOT NULL,
                revision BIGINT NOT NULL, page INTEGER NOT NULL, start_pos INTEGER NOT NULL,
                end_pos INTEGER NOT NULL, body TEXT NOT NULL, terms TEXT NOT NULL,
                embedding {vector} NOT NULL,
                FOREIGN KEY (tenant,document_id) REFERENCES documents ON DELETE CASCADE)""",
            "CREATE INDEX chunk_source ON chunks(tenant,document_id,revision)",
            """CREATE TABLE edges (
                chunk_id TEXT NOT NULL REFERENCES chunks(chunk_id) ON DELETE CASCADE,
                src TEXT NOT NULL, predicate TEXT NOT NULL, dst TEXT NOT NULL,
                PRIMARY KEY (chunk_id,src,predicate,dst))""",
            "CREATE INDEX edges_src ON edges(src)",
            "CREATE INDEX edges_dst ON edges(dst)",
            """CREATE TABLE threads (
                thread_id TEXT PRIMARY KEY, key_id TEXT NOT NULL REFERENCES api_keys(key_id),
                version INTEGER NOT NULL, collection TEXT NOT NULL, last_question TEXT NOT NULL,
                expires DOUBLE PRECISION NOT NULL)""",
            """CREATE TABLE preferences (
                key_id TEXT NOT NULL REFERENCES api_keys(key_id), name TEXT NOT NULL, value TEXT NOT NULL,
                source TEXT NOT NULL, expires DOUBLE PRECISION NOT NULL, PRIMARY KEY(key_id,name))""",
            """CREATE TABLE checkpoints (
                tenant TEXT NOT NULL, connector TEXT NOT NULL, cursor_value TEXT NOT NULL,
                PRIMARY KEY(tenant,connector))""",
            """CREATE TABLE responses (
                answer_id TEXT PRIMARY KEY, key_id TEXT NOT NULL REFERENCES api_keys(key_id),
                status TEXT NOT NULL, created DOUBLE PRECISION NOT NULL,
                rating TEXT CHECK(rating IN ('up','down')))""",
        ]
        if db.pg:
            statements += [
                "CREATE INDEX chunk_fts ON chunks USING gin(to_tsvector('simple',terms))",
                "CREATE INDEX chunk_ann ON chunks USING hnsw(embedding vector_cosine_ops)",
            ]
        else:
            statements += [
                "CREATE VIRTUAL TABLE terms_fts USING fts5(terms)",
                """CREATE TRIGGER fts_add AFTER INSERT ON chunks BEGIN
                    INSERT INTO terms_fts(rowid,terms) VALUES(new.rowid,new.terms); END""",
                """CREATE TRIGGER fts_remove AFTER DELETE ON chunks BEGIN
                    DELETE FROM terms_fts WHERE rowid=old.rowid; END""",
            ]
        for statement in statements:
            s.execute(statement)
        if db.pg and db.cfg.pg_read_role:
            from app.db.rls import install
            install(s)
        s.execute("INSERT INTO schema_meta VALUES(1,1,?)", (db.cfg.profile,))
