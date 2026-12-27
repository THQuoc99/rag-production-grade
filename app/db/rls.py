"""Optional PostgreSQL guard for the search path, installed at schema bootstrap."""
import json


def install(s):
    s.execute("GRANT SELECT ON schema_meta TO rag_service")
    s.execute("""GRANT SELECT, INSERT, UPDATE, DELETE ON documents,acl,jobs,chunks,edges,threads,
                 preferences,responses,checkpoints,api_keys TO rag_service""")
    s.execute("GRANT SELECT ON documents,acl,chunks,edges TO rag_search")
    # The index worker uses rag_service. Search explicitly drops to a read-only role.
    acl = """(current_setting('rag.admin',true)='1'
        OR NOT EXISTS (SELECT 1 FROM acl a WHERE a.tenant=documents.tenant
                       AND a.document_id=documents.document_id)
        OR EXISTS (SELECT 1 FROM acl a WHERE a.tenant=documents.tenant
                   AND a.document_id=documents.document_id AND a.group_name IN (
                        SELECT jsonb_array_elements_text(NULLIF(current_setting('rag.groups',true),'')::jsonb))))"""
    policies = {
        "acl": "tenant = current_setting('rag.tenant',true)",
        "documents": "tenant=current_setting('rag.tenant',true) AND state='ready' AND " + acl,
        "chunks": """EXISTS (SELECT 1 FROM documents d WHERE d.tenant=chunks.tenant
                         AND d.document_id=chunks.document_id AND d.revision=chunks.revision)""",
        "edges": "EXISTS (SELECT 1 FROM chunks c WHERE c.chunk_id=edges.chunk_id)",
    }
    for table, condition in policies.items():
        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        s.execute(f"CREATE POLICY service ON {table} FOR ALL TO rag_service USING (true) WITH CHECK (true)")
        s.execute(f"CREATE POLICY scoped ON {table} FOR SELECT TO rag_search USING ({condition})")


def restrict(s, actor):
    if not s.scoped:
        return
    s.execute("SET LOCAL ROLE rag_search")
    s.execute("SELECT set_config('rag.tenant',?,true)", (actor.tenant,))
    s.execute("SELECT set_config('rag.groups',?,true)", (json.dumps(actor.groups),))
    s.execute("SELECT set_config('rag.admin',?,true)", ("1" if actor.role=="admin" else "0",))
