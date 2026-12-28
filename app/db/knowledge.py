"""Separate database for Documents. Only the owner migrates and provisions it."""

import hashlib
import os
import secrets

from pydantic import SecretStr, TypeAdapter

from app.core.config import Settings
from app.core.errors import Problem
from app.core.types import Slug
from app.db.database import Database, Session

TABLES = (
    "CREATE TABLE documents_meta (version INTEGER PRIMARY KEY CHECK(version=1))",
    """CREATE TABLE members (
        tenant TEXT NOT NULL, user_id TEXT NOT NULL, credential_hash TEXT UNIQUE NOT NULL,
        admin INTEGER NOT NULL CHECK(admin IN (0,1)), enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
        PRIMARY KEY (tenant,user_id))""",
    """CREATE TABLE sessions (
        token_hash TEXT PRIMARY KEY NOT NULL, tenant TEXT NOT NULL, user_id TEXT NOT NULL,
        csrf TEXT NOT NULL, expires BIGINT NOT NULL,
        FOREIGN KEY (tenant,user_id) REFERENCES members)""",
    "CREATE INDEX sessions_member ON sessions(tenant,user_id)",
    """CREATE TABLE kbs (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, name TEXT NOT NULL,
        PRIMARY KEY (tenant,kb_id))""",
    """CREATE TABLE kb_grants (
        tenant TEXT NOT NULL, user_id TEXT NOT NULL, kb_id TEXT NOT NULL,
        can_read INTEGER NOT NULL CHECK(can_read IN (0,1)),
        can_manage INTEGER NOT NULL CHECK(can_manage IN (0,1)),
        can_history INTEGER NOT NULL CHECK(can_history IN (0,1)),
        CHECK(can_manage=1 OR can_read=1),
        PRIMARY KEY (tenant,user_id,kb_id),
        FOREIGN KEY (tenant,user_id) REFERENCES members,
        FOREIGN KEY (tenant,kb_id) REFERENCES kbs)""",
    "CREATE INDEX grants_kb ON kb_grants(tenant,kb_id)",
    """CREATE TABLE kb_groups (
        tenant TEXT NOT NULL, user_id TEXT NOT NULL, kb_id TEXT NOT NULL, group_id TEXT NOT NULL,
        PRIMARY KEY (tenant,user_id,kb_id,group_id),
        FOREIGN KEY (tenant,user_id,kb_id) REFERENCES kb_grants ON DELETE CASCADE)""",
    """CREATE TABLE domains (
        tenant TEXT NOT NULL, kb_id TEXT NOT NULL, domain_id TEXT NOT NULL, name TEXT NOT NULL,
        PRIMARY KEY (tenant,kb_id,domain_id),
        FOREIGN KEY (tenant,kb_id) REFERENCES kbs)""",
    """CREATE TABLE sites (
        tenant TEXT NOT NULL, slug TEXT UNIQUE NOT NULL, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
        PRIMARY KEY (tenant,slug))""",
    """CREATE TABLE site_kbs (
        tenant TEXT NOT NULL, slug TEXT NOT NULL, kb_id TEXT NOT NULL,
        PRIMARY KEY (tenant,slug,kb_id),
        FOREIGN KEY (tenant,slug) REFERENCES sites,
        FOREIGN KEY (tenant,kb_id) REFERENCES kbs)""",
    "CREATE INDEX site_kbs_kb ON site_kbs(tenant,kb_id)",
)


def database(url: str) -> Database:
    if not url:
        raise ValueError("DOCUMENTS_DATABASE required")
    # Only Database's connection fields are needed. Never consult .env or RAG_*.
    return Database(Settings.model_construct(database=SecretStr(url), pg_read_role=False))


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def provision(s: Session, tenant: str, user_id: str, *, admin: bool = False) -> str:
    """Owner-only. Transfer the returned credential once through a secure channel."""
    slug = TypeAdapter(Slug)
    key = secrets.token_urlsafe(32)
    s.execute(
        "INSERT INTO members VALUES (?,?,?,?,1)",
        (slug.validate_python(tenant), slug.validate_python(user_id), digest(key), int(admin)),
    )
    return key


def _policies(s: Session):
    # Each subquery is itself subject to the referenced table's SELECT policy.
    predicates = {
        "sessions": """token_hash=current_setting('docs.session',true)
                       AND expires>extract(epoch FROM statement_timestamp())""",
        "members": """enabled=1 AND (credential_hash=current_setting('docs.login',true)
                      OR EXISTS (SELECT FROM sessions t
                          WHERE (t.tenant,t.user_id)=(members.tenant,members.user_id)))""",
        "kb_grants": """EXISTS (SELECT FROM members m JOIN sessions t USING(tenant,user_id)
                        WHERE (m.tenant,m.user_id)=(kb_grants.tenant,kb_grants.user_id))""",
        "kb_groups": """EXISTS (SELECT FROM kb_grants g WHERE g.can_read=1 AND
                        (g.tenant,g.user_id,g.kb_id)=(kb_groups.tenant,kb_groups.user_id,kb_groups.kb_id))""",
        "kbs": "EXISTS (SELECT FROM kb_grants g WHERE (g.tenant,g.kb_id)=(kbs.tenant,kbs.kb_id))",
        "domains": "EXISTS (SELECT FROM kb_grants g WHERE (g.tenant,g.kb_id)=(domains.tenant,domains.kb_id))",
        "sites": "slug=current_setting('docs.site',true) AND enabled=1",
        "site_kbs": "EXISTS (SELECT FROM sites p WHERE (p.tenant,p.slug)=(site_kbs.tenant,site_kbs.slug))",
    }
    s.execute("GRANT SELECT ON documents_meta TO documents_api")
    for table, condition in predicates.items():
        s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        s.execute(f"GRANT SELECT ON {table} TO documents_api")
        s.execute(f"CREATE POLICY visible ON {table} FOR SELECT TO documents_api USING ({condition})")
    s.execute("GRANT INSERT,DELETE ON sessions TO documents_api")
    s.execute("""CREATE POLICY login ON sessions FOR INSERT TO documents_api WITH CHECK (
        EXISTS (SELECT FROM members m WHERE (m.tenant,m.user_id)=(sessions.tenant,sessions.user_id)
                AND m.credential_hash=current_setting('docs.login',true)))""")
    s.execute("""CREATE POLICY logout ON sessions FOR DELETE TO documents_api
                 USING (token_hash=current_setting('docs.session',true))""")
    s.execute("GRANT INSERT ON domains TO documents_api")
    s.execute("""CREATE POLICY manage ON domains FOR INSERT TO documents_api WITH CHECK (
        EXISTS (SELECT FROM kb_grants g WHERE g.can_manage=1
                AND (g.tenant,g.kb_id)=(domains.tenant,domains.kb_id)))""")


def _revoke_on_change(s: Session):
    # Invalidate old sessions even if the account is later re-enabled.
    trigger = """CREATE TRIGGER revoke_sessions AFTER UPDATE OF enabled,credential_hash ON members
                 FOR EACH ROW WHEN (NEW.enabled=0 OR NEW.credential_hash<>OLD.credential_hash)"""
    revoke = "DELETE FROM sessions WHERE tenant=OLD.tenant AND user_id=OLD.user_id"
    if s.pg:
        s.execute(f"""CREATE FUNCTION revoke_member_sessions() RETURNS trigger LANGUAGE plpgsql
                      AS $revoke$ BEGIN {revoke}; RETURN NEW; END; $revoke$""")
        s.execute(trigger + " EXECUTE FUNCTION revoke_member_sessions()")
    else:
        s.execute(f"{trigger} BEGIN {revoke}; END")


def migrate(db: Database):
    """Atomic bootstrap. Never install into an existing unrelated schema."""
    with db.session(write=True) as s:
        tables = s.all(
            """SELECT tablename AS name FROM pg_tables
               WHERE schemaname NOT IN ('pg_catalog','information_schema')
               AND left(schemaname,3)<>'pg_'"""
            if s.pg
            else "SELECT name FROM sqlite_master WHERE type='table'"
        )
        if tables:
            found = {row["name"] for row in tables}
            expected = {sql.split()[2] for sql in TABLES if sql.startswith("CREATE TABLE ")}
            if "ingestion_meta" in found:
                from app.db.ingestion import TABLES as ingestion_tables

                expected.update(ingestion_tables)
            if "access_managers" in found:
                expected.update({"access_managers", "access_events"})
            if "format_meta" in found:
                from app.db.document_formats import TABLES as format_tables

                expected.update(format_tables)
            if "review_meta" in found:
                from app.db.review import TABLES as review_tables
                expected.update(review_tables)
            if "native_text_meta" in found:
                expected.add("native_text_meta")
            if "canonical_documents" in found:
                expected.add("canonical_documents")
            if "orchestration_meta" in found:
                from app.db.orchestration import TABLES as orchestration_tables

                expected.update(orchestration_tables)
            if found != expected or not s.one("SELECT 1 FROM documents_meta WHERE version=1"):
                raise RuntimeError("Expected a dedicated empty database or Documents schema v1")
            return
        for sql in TABLES:
            s.execute(sql)
        if s.pg:
            _policies(s)
        _revoke_on_change(s)
        s.execute("INSERT INTO documents_meta VALUES (1)")


def check_runtime(db: Database):
    with db.session() as s:
        if not s.one("SELECT 1 FROM documents_meta WHERE version=1"):
            raise RuntimeError("Migrate Documents first")
        if s.pg and not s.one("""SELECT 1 WHERE current_user='documents_api'
            AND row_security_active('members') AND row_security_active('sessions')
            AND row_security_active('kb_grants') AND row_security_active('kb_groups')
            AND row_security_active('kbs') AND row_security_active('domains')
            AND row_security_active('sites') AND row_security_active('site_kbs')"""):
            raise RuntimeError("Documents requires documents_api with active RLS")


def resolve_site(db: Database, slug: str) -> tuple[str, list[str]]:
    """Internal lookup only. This does not authorize access to any document."""
    with db.session() as s:
        if s.pg:
            s.execute("SELECT set_config('docs.site',?,true)", (slug,))
        rows = s.all(
            """SELECT tenant,kb_id FROM sites JOIN site_kbs USING(tenant,slug)
                        WHERE slug=? AND enabled=1 ORDER BY kb_id""",
            (slug,),
        )
        if not rows:
            raise Problem(404, "site_unavailable")
        return rows[0]["tenant"], [r["kb_id"] for r in rows]


if __name__ == "__main__":
    migrate(database(os.environ["DOCUMENTS_DATABASE"]))
