"""Explicit access administration, provisioned by the database owner."""
import json
import time
from uuid import uuid4

from app.core.errors import Problem

TABLES = {"access_managers", "access_events"}


def installed(s):
    if s.pg:
        return bool(s.one("SELECT to_regclass('public.access_managers') AS name")["name"])
    return bool(s.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='access_managers'"))


def permitted(s, member):
    return installed(s) and bool(s.one(
        "SELECT 1 FROM access_managers WHERE tenant=? AND user_id=?",
        (member["tenant"], member["user_id"])))


def require(s, member):
    if not permitted(s, member):
        raise Problem(403, "access_management_forbidden")


def migrate(db):
    """Owner-run additive migration. Never run on application startup."""
    with db.session(write=True) as s:
        if installed(s):
            return
        s.execute("""CREATE TABLE access_managers (
            tenant TEXT NOT NULL, user_id TEXT NOT NULL, PRIMARY KEY(tenant,user_id),
            FOREIGN KEY(tenant,user_id) REFERENCES members)""")
        s.execute("""CREATE TABLE access_events (
            event_id TEXT PRIMARY KEY, tenant TEXT NOT NULL, actor TEXT NOT NULL,
            target TEXT NOT NULL, kb_id TEXT NOT NULL, before_json TEXT NOT NULL,
            after_json TEXT NOT NULL, created BIGINT NOT NULL)""")
        if s.pg:
            s.execute("""CREATE FUNCTION public.docs_access_manager(scope TEXT) RETURNS boolean
                LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,public AS $fn$
                SELECT EXISTS (SELECT 1 FROM public.access_managers a
                  JOIN public.members m USING(tenant,user_id)
                  JOIN public.sessions t USING(tenant,user_id)
                  WHERE a.tenant=scope AND m.enabled=1
                  AND t.token_hash=current_setting('docs.session',true)
                  AND t.expires>extract(epoch FROM statement_timestamp()))
                $fn$""")
            s.execute("REVOKE ALL ON FUNCTION public.docs_access_manager(TEXT) FROM PUBLIC")
            s.execute("GRANT EXECUTE ON FUNCTION public.docs_access_manager(TEXT) TO documents_api")
            for table in TABLES:
                s.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            s.execute("GRANT SELECT ON access_managers TO documents_api")
            s.execute("""CREATE POLICY own_manager ON access_managers FOR SELECT TO documents_api
                USING (EXISTS (SELECT 1 FROM sessions t WHERE t.tenant=access_managers.tenant
                    AND t.user_id=access_managers.user_id))""")
            for table in ("members", "kbs", "kb_grants", "kb_groups"):
                s.execute(f"""CREATE POLICY access_read ON {table} FOR SELECT TO documents_api
                    USING (public.docs_access_manager(tenant))""")
            for table in ("kb_grants", "kb_groups"):
                s.execute(f"GRANT INSERT,UPDATE,DELETE ON {table} TO documents_api")
                s.execute(f"""CREATE POLICY access_write ON {table} FOR ALL TO documents_api
                    USING (public.docs_access_manager(tenant))
                    WITH CHECK (public.docs_access_manager(tenant))""")
            s.execute("GRANT INSERT ON access_events TO documents_api")
            s.execute("""CREATE POLICY audit_write ON access_events FOR INSERT TO documents_api
                WITH CHECK (public.docs_access_manager(tenant) AND EXISTS (
                  SELECT 1 FROM sessions t WHERE t.tenant=access_events.tenant
                  AND t.user_id=access_events.actor))""")


def provision_manager(s, tenant, user):
    """Owner-provisioned enterprise IT administrator with tenant setup rights."""
    s.execute("INSERT INTO access_managers VALUES (?,?) ON CONFLICT DO NOTHING", (tenant, user))
    s.execute("""INSERT INTO kb_grants(tenant,user_id,kb_id,can_read,can_manage,can_history)
        SELECT tenant,?,kb_id,0,1,0 FROM kbs WHERE tenant=?
        ON CONFLICT(tenant,user_id,kb_id) DO UPDATE SET can_manage=1""", (user,tenant))


def inventory(s, member):
    require(s, member)
    tenant = member["tenant"]
    return {
        "spaces": [dict(r) for r in s.all("SELECT kb_id,name FROM kbs WHERE tenant=? ORDER BY name", (tenant,))],
        "members": [dict(r) for r in s.all("SELECT user_id FROM members WHERE tenant=? AND enabled=1 ORDER BY user_id", (tenant,))],
    }


def listing(s, member, kb):
    require(s, member)
    tenant = member["tenant"]
    if not s.one("SELECT 1 FROM kbs WHERE tenant=? AND kb_id=?", (tenant, kb)):
        raise Problem(404, "space_not_found")
    rows = s.all("""SELECT g.user_id,g.can_read,g.can_manage,g.can_history
        FROM kb_grants g WHERE tenant=? AND kb_id=? ORDER BY user_id""", (tenant, kb))
    return [dict(r, can_read=True, can_history=True, groups=[]) for r in rows]


def change(s, member, kb, user, body):
    listing(s, member, kb)
    tenant = member["tenant"]
    if user == member["user_id"]:
        raise Problem(403, "self_access_change_forbidden")
    if not s.one("SELECT 1 FROM members WHERE tenant=? AND user_id=? AND enabled=1", (tenant, user)):
        raise Problem(404, "member_not_found")
    # Serialize grant updates without granting UPDATE on identity records.
    if s.pg:
        s.execute("SELECT pg_advisory_xact_lock(hashtextextended(?,0))", (tenant + ":" + user,))
    previous = next((r for r in listing(s, member, kb) if r["user_id"] == user), None)
    if body is None:
        s.execute("DELETE FROM kb_groups WHERE tenant=? AND user_id=? AND kb_id=?", (tenant,user,kb))
        s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id=? AND kb_id=?", (tenant,user,kb))
        current = None
    else:
        current = {"can_read": True, "can_manage": body["can_manage"], "can_history": True, "groups": []}
        s.execute("""INSERT INTO kb_grants VALUES (?,?,?,?,?,?)
          ON CONFLICT(tenant,user_id,kb_id) DO UPDATE SET can_read=excluded.can_read,
          can_manage=excluded.can_manage,can_history=excluded.can_history""",
          (tenant,user,kb,int(current["can_read"]),int(current["can_manage"]),int(current["can_history"])))
        s.execute("DELETE FROM kb_groups WHERE tenant=? AND user_id=? AND kb_id=?", (tenant,user,kb))
    s.execute("INSERT INTO access_events VALUES (?,?,?,?,?,?,?,?)",
        (uuid4().hex,tenant,member["user_id"],user,kb,json.dumps(previous),json.dumps(current),int(time.time())))
    return {"user_id":user,"updated":True}
