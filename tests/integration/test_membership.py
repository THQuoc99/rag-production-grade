"""Membership authorization, CSRF, tenant isolation and immediate revocation."""
from tests.integration.test_knowledge import KnowledgeFixture
from app.knowledge import create_app
from app.db.knowledge_membership import migrate, provision_manager
import httpx

class Membership(KnowledgeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        migrate(self.owner)
        migrate(self.owner)
        with self.owner.session(write=True) as s:
            provision_manager(s,self.a,"it")
        self.path="/v1/kbs/shared/members/reader"

    async def test_grant_revoke_and_audit(self):
        await self.login("reader")
        token=self.client.cookies.get("__Host-documents")
        await self.login("it")
        body={"can_manage":False}
        profile=(await self.client.get("/v1/session")).json()
        self.assertTrue(profile["can_manage_access"])
        self.assertEqual({k["kb_id"] for k in profile["kbs"] if k["can_manage"]},{"shared","other"})
        self.assertTrue(next(k for k in profile["kbs"] if k["kb_id"]=="other")["can_read"])
        self.assertEqual((await self.client.get("/v1/access")).status_code,200)
        self.assertEqual((await self.client.put(self.path,json=body)).status_code,403)
        self.assertEqual((await self.client.put(self.path,json=body,headers=self.csrf)).status_code,200)
        with self.owner.session() as s:
            grant=s.one("SELECT can_read,can_manage,can_history FROM kb_grants WHERE tenant=? AND user_id='reader' AND kb_id='shared'",(self.a,))
            self.assertEqual(tuple(grant),(1,0,1))
        self.assertEqual((await self.client.get("/v1/kbs/shared/members")).json()[1]["groups"],[])
        self.assertEqual((await self.client.delete(self.path,headers=self.csrf)).status_code,204)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=create_app(self.api)),base_url="https://kb.test") as reader:
            r=await reader.get("/v1/kbs",headers={"Cookie":"__Host-documents="+token})
            self.assertEqual(r.json(),[])
            self.assertEqual((await reader.get("/v1/kbs/shared/domains",headers={"Cookie":"__Host-documents="+token})).status_code,403)
        with self.owner.session() as s:
            self.assertEqual(s.one("SELECT count(*) n FROM access_events WHERE tenant=?",(self.a,))["n"],2)

    async def test_denials_and_tenant(self):
        for role in ("reader","admin"):
            await self.login(role)
            self.assertEqual((await self.client.get("/v1/access")).status_code,403)
            self.assertEqual((await self.client.delete(self.path,headers=self.csrf)).status_code,403)
        await self.login("it")
        body={"can_manage":False}
        self.assertEqual((await self.client.put("/v1/kbs/shared/members/it",json=body,headers=self.csrf)).status_code,403)
        self.assertEqual((await self.client.put(self.path,json={**body,"tenant":self.b},headers=self.csrf)).status_code,422)
        self.assertEqual((await self.client.put(self.path,json={**body,"groups":[]},headers=self.csrf)).status_code,422)
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='it'",(self.a,))
        self.assertEqual((await self.client.put(self.path,json=body,headers=self.csrf)).status_code,200)
        await self.login("it",self.b)
        self.assertEqual((await self.client.get("/v1/access")).status_code,403)

class ChatMembership(__import__("unittest").IsolatedAsyncioTestCase):
    async def test_open_session_loses_search_after_revocation(self):
        import json
        from tests.integration.test_admin import AdminMetrics
        from tests.integration.test_txt import SAMPLE
        from app.db.knowledge import provision
        fixture=AdminMetrics()
        await fixture.asyncSetUp()
        self.addAsyncCleanup(fixture.asyncTearDown)
        migrate(fixture.db)
        with fixture.db.session(write=True) as s:
            provision_manager(s,"t1","it1")
            key=provision(s,"t1","newreader")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=fixture.app),base_url="https://kb.test") as manager, httpx.AsyncClient(transport=httpx.ASGITransport(app=fixture.app),base_url="https://kb.test") as reader:
            login=await manager.post("/v1/session",headers={"X-Requested-With":"documents"},json={"credential":fixture.it_key})
            csrf={"X-CSRF-Token":login.json()["csrf_token"]}
            upload=await manager.post("/v1/kbs/k02/documents",headers={**csrf,"Idempotency-Key":"membership-chat"},
                files={"file":("sample.txt",SAMPLE,"text/plain")},
                data={"metadata":json.dumps({"title":"Policy","domain_id":"returns","kind":"policy","valid_from":"2026-01-01"})})
            self.assertEqual(upload.status_code,202)
            self.assertTrue(fixture.worker.once())
            path="/v1/kbs/k02/members/newreader"
            self.assertEqual((await manager.put(path,headers=csrf,json={"can_manage":False})).status_code,200)
            signed=await reader.post("/v1/session",headers={"X-Requested-With":"documents"},json={"credential":key})
            read_csrf={"X-CSRF-Token":signed.json()["csrf_token"]}
            question={"question":"Khi xưởng thêu sai mẫu, khách gửi ảnh?"}
            before=await reader.post("/v1/search",headers=read_csrf,json=question)
            self.assertEqual(before.status_code,200)
            self.assertTrue(before.json()["hits"])
            ref=before.json()["hits"][0]["chunk_id"]
            self.assertEqual((await manager.delete(path,headers=csrf)).status_code,204)
            after=await reader.post("/v1/search",headers=read_csrf,json=question)
            self.assertEqual(after.status_code,200)
            self.assertEqual(after.json()["hits"],[])
            self.assertIn((await reader.get("/v1/citations/"+ref)).status_code,(403,404))

