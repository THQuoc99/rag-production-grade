import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

from app.core.errors import Problem
from app.db.knowledge import database, migrate, provision, resolve_site
from app.knowledge import COOKIE, create_app

LOGIN = {"X-Requested-With": "documents"}
DOMAINS = "/v1/kbs/shared/domains"
DOMAIN = {"domain_id": "policy", "name": "Returns"}


class KnowledgeFixture(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        url = f"sqlite:///{Path(tmp.name) / 'test.db'}"
        if "TEST_DOCUMENTS_OWNER_DSN" in os.environ:
            url = os.environ["TEST_DOCUMENTS_OWNER_DSN"]
            api_url = os.environ["TEST_DOCUMENTS_API_DSN"]
            for dsn in (url, api_url):
                info = urlsplit(dsn)
                if info.scheme != "postgresql" or info.path != "/documents_test" or info.query:
                    raise ValueError("Use an isolated documents_test database")
            self.api = database(api_url)
        else:
            self.api = database(url)
        self.owner = database(url)
        migrate(self.owner)
        self.a, self.b = uuid4().hex, uuid4().hex
        self.keys = {}
        with self.owner.session(write=True) as s:
            for tenant in (self.a, self.b):
                for kb in ("shared", "other"):
                    s.execute("INSERT INTO kbs VALUES (?,?,?)", (tenant, kb, tenant + kb))
                for user in ("admin", "reader", "it"):
                    self.keys[tenant, user] = provision(s, tenant, user, admin=user == "admin")
                s.execute("INSERT INTO kb_grants VALUES (?, 'reader','shared',1,0,0)", (tenant,))
                s.execute("INSERT INTO kb_grants VALUES (?, 'it','shared',0,1,0)", (tenant,))
                s.execute("INSERT INTO kb_groups VALUES (?, 'reader','shared','sales')", (tenant,))
                s.execute("INSERT INTO sites VALUES (?,?,1)", (tenant, tenant))
                s.execute("INSERT INTO site_kbs VALUES (?,?,'shared')", (tenant, tenant))
        migrate(self.owner)  # Second migration must preserve all rows and policies.
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(self.api)), base_url="https://kb.test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def login(self, user, tenant=None):
        key = self.keys[tenant or self.a, user]
        r = await self.client.post("/v1/session", headers=LOGIN, json={"credential": key})
        self.assertEqual(r.status_code, 200)
        for flag in ("Secure", "HttpOnly", "SameSite=strict", "Path=/"):
            self.assertIn(flag, r.headers["set-cookie"])
        self.assertNotIn(key, r.text)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertTrue(r.headers["x-request-id"])
        self.csrf = {"X-CSRF-Token": r.json()["csrf_token"]}
        return r.json()


class Knowledge(KnowledgeFixture):
    async def test_identical_ids_and_it_scope(self):
        for tenant in (self.a, self.b):
            profile = await self.login("it", tenant)
            self.assertTrue(profile["kbs"][0]["can_read"])
            self.assertTrue(profile["kbs"][0]["can_history"])
            r = await self.client.post(DOMAINS, json=DOMAIN)
            self.assertEqual(r.status_code, 403)
            for kb in ("other", "unknown"):
                path = f"/v1/kbs/{kb}/domains"
                self.assertEqual((await self.client.get(path)).status_code, 403)
                r = await self.client.post(path, json=DOMAIN, headers=self.csrf)
                self.assertEqual(r.status_code, 403)
            item = dict(DOMAIN, name=tenant)
            for expected in (201, 409):
                r = await self.client.post(DOMAINS, json=item, headers=self.csrf)
                self.assertEqual(r.status_code, expected)
        for tenant in (self.a, self.b):
            profile = await self.login("reader", tenant)
            self.assertEqual(profile["kbs"][0]["groups"], [])
            self.assertEqual((await self.client.get(DOMAINS)).json(), [dict(DOMAIN, name=tenant)])
            r = await self.client.get("/v1/kbs", headers={"X-Tenant": self.b, "X-Role": "admin"})
            self.assertEqual([k["name"] for k in r.json()], [tenant + "shared"])
            r = await self.client.post(DOMAINS, headers=self.csrf, json=DOMAIN)
            self.assertEqual(r.status_code, 403)

    async def test_admin_and_revocation(self):
        profile = await self.login("admin")
        self.assertTrue(profile["admin"])
        self.assertEqual(profile["kbs"], [])
        self.assertEqual((await self.client.get(DOMAINS)).status_code, 403)
        self.assertEqual(
            (await self.client.post(DOMAINS, headers=self.csrf, json=DOMAIN)).status_code, 403
        )
        with self.owner.session(write=True) as s:
            s.execute("INSERT INTO kb_grants VALUES (?,'admin','other',1,0,1)", (self.a,))
        self.assertEqual((await self.client.get("/v1/kbs")).json()[0]["kb_id"], "other")
        await self.login("it")
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,))
        self.assertEqual(
            (await self.client.post(DOMAINS, headers=self.csrf, json=DOMAIN)).status_code, 403
        )
        with self.owner.session(write=True) as s:
            s.execute("UPDATE members SET enabled=0 WHERE tenant=?", (self.a,))
        self.assertEqual((await self.client.get("/v1/session")).status_code, 401)

        with self.owner.session(write=True) as s:
            s.execute("UPDATE members SET enabled=1 WHERE tenant=?", (self.a,))
        self.assertEqual((await self.client.get("/v1/session")).status_code, 401)

    async def test_denied_requests_and_storage(self):
        r = await self.client.post("/v1/session", headers=LOGIN, json={"credential": "z" * 43})
        self.assertEqual(r.status_code, 401)
        self.assertNotIn(COOKIE, self.client.cookies)
        self.assertEqual((await self.client.get("/v1/public/kbs")).status_code, 404)
        await self.login("it")
        stale = self.csrf
        await self.login("it")
        r = await self.client.post(DOMAINS, headers=stale, json=DOMAIN)
        self.assertEqual(r.status_code, 403)
        self.assertEqual((await self.client.get(DOMAINS)).json(), [])
        with self.owner.session() as s:
            rows = s.all(
                "SELECT token_hash,credential_hash FROM sessions JOIN members USING(tenant,user_id) WHERE tenant=?",
                (self.a,),
            )
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertNotEqual(row["token_hash"], self.client.cookies[COOKIE])
            self.assertNotEqual(row["credential_hash"], self.keys[self.a, "it"])

        with self.owner.session(write=True) as s:
            s.execute(
                "UPDATE members SET credential_hash=? WHERE tenant=? AND user_id='it'",
                (uuid4().hex, self.a),
            )
        self.assertEqual((await self.client.get("/v1/session")).status_code, 401)
        old = {"credential": self.keys[self.a, "it"]}
        self.assertEqual(
            (await self.client.post("/v1/session", headers=LOGIN, json=old)).status_code, 401
        )

    async def test_forgery_logout_expiry(self):
        r = await self.client.get("/v1/kbs", headers={"Authorization": "Bearer legacy"})
        self.assertEqual(r.status_code, 401)
        key = self.keys[self.a, "it"]
        payload = {"credential": key}
        self.assertEqual((await self.client.post("/v1/session", json=payload)).status_code, 403)
        r = await self.client.post("/v1/session", headers=LOGIN, json=dict(payload, role="it"))
        self.assertEqual(r.status_code, 422)
        self.assertNotIn(key, r.text)
        await self.login("it")
        r = await self.client.post(
            DOMAINS, headers=self.csrf, json=dict(DOMAIN, tenant=self.b, kb="other")
        )
        self.assertEqual(r.status_code, 422)
        self.assertEqual((await self.client.get("/v1/kbs?tenant=x")).status_code, 422)
        token = self.client.cookies[COOKIE]
        self.assertEqual((await self.client.delete("/v1/session")).status_code, 403)
        self.assertEqual((await self.client.delete("/v1/session", headers=self.csrf)).status_code, 204)
        r = await self.client.get("/v1/session", headers={"Cookie": f"{COOKIE}={token}"})
        self.assertEqual(r.status_code, 401)
        await self.login("reader")
        with self.owner.session(write=True) as s:
            s.execute("UPDATE sessions SET expires=0 WHERE tenant=?", (self.a,))
        self.assertEqual((await self.client.get("/v1/session")).status_code, 401)

    async def test_site_scope(self):
        self.assertEqual(resolve_site(self.api, self.a), (self.a, ["shared"]))
        with self.owner.session(write=True) as s:
            s.execute("UPDATE sites SET enabled=0 WHERE tenant=?", (self.a,))
            s.execute("INSERT INTO sites VALUES (?, 'empty' || ?,1)", (self.a, self.a))
        for slug in (self.a, "missing", "empty" + self.a):
            with self.assertRaises(Problem) as ctx:
                resolve_site(self.api, slug)
            self.assertEqual(ctx.exception.status, 404)
        if self.owner.pg:
            import psycopg

            violation = psycopg.errors.ForeignKeyViolation
        else:
            violation = sqlite3.IntegrityError
        with self.assertRaises(violation), self.owner.session(write=True) as s:
            s.execute("INSERT INTO site_kbs VALUES (?,?,'other')", (self.a, self.b))

    async def test_postgres_policy_without_app_predicates(self):
        if not self.owner.pg:
            self.skipTest("requires disposable PostgreSQL test DSNs")
        import hashlib

        import psycopg

        await self.login("reader")
        digest = hashlib.sha256(self.client.cookies[COOKIE].encode()).hexdigest()
        with self.api.session() as s:
            self.assertEqual(s.all("SELECT * FROM kbs"), [])
            s.execute("SELECT set_config('docs.session',?,true)", (digest,))
            self.assertEqual(
                s.all("SELECT tenant,kb_id FROM kbs"), [{"tenant": self.a, "kb_id": "shared"}]
            )
        with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.api.session(write=True) as s:
            s.execute("SELECT set_config('docs.session',?,true)", (digest,))
            s.execute("INSERT INTO domains VALUES (?,'shared','x','test')", (self.a,))

        await self.login("it")
        digest = hashlib.sha256(self.client.cookies[COOKIE].encode()).hexdigest()
        for tenant, kb in ((self.b, "shared"), (self.a, "other")):
            with (
                self.assertRaises(psycopg.errors.InsufficientPrivilege),
                self.api.session(write=True) as s,
            ):
                s.execute("SELECT set_config('docs.session',?,true)", (digest,))
                s.execute("INSERT INTO domains VALUES (?,?,'x','test')", (tenant, kb))

    async def test_refuse_unrelated_database(self):
        if self.owner.pg:
            with self.assertRaises(RuntimeError):
                create_app(self.owner)
            return
        path = self.owner.path.with_name("old.db")
        old = database("sqlite:///" + str(path))
        with old.session(write=True) as s:
            s.execute("CREATE TABLE schema_meta (id INTEGER)")
        with self.assertRaises(RuntimeError):
            migrate(old)
        with old.session() as s:
            self.assertEqual(len(s.all("SELECT name FROM sqlite_master WHERE type='table'")), 1)
