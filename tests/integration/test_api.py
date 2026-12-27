import json
from io import BytesIO
import unittest

import httpx
from docx import Document
from pypdf import PdfWriter

from app.main import create_app
from app.db.access import revoke
from app.plugins.ports import Plugins
from tests.support import setup_case


class API(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        setup_case(self)
        self.app = create_app(self.cfg)
        await self.enterAsyncContext(self.app.router.lifespan_context(self.app))
        self.rt = self.app.state.runtime
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            base_url="http://test", transport=httpx.ASGITransport(app=self.app)))

    async def call(self, verb, path, who="a", **kwargs):
        headers = {"Authorization": "Bearer "+self.tokens[who]} if who else {}
        return await self.client.request(verb, "/v1/"+path, headers=headers, **kwargs)

    async def put(self, doc="policy", text="Áo trơn đổi size trong 14 ngày.", rev=1, **more):
        res = await self.call("PUT","documents/"+doc,"admin",
                              json={"title":"Quy định","text":text,"revision":rev,**more})
        self.assertEqual(res.status_code,202,res.text)
        return res.json()

    async def ask(self, who="a", **more):
        return await self.call("POST","answers",who,json={"question":"Đổi size áo trơn", **more})

    async def test_auth_and_validation(self):
        self.assertEqual((await self.ask(None)).status_code,401)
        self.assertEqual((await self.ask(tenant="two")).status_code,422)
        self.assertEqual((await self.ask(as_of="2025-02-30")).status_code,422)
        res = await self.call("PUT","documents/a",json={"title":"a","text":"a","revision":1})
        self.assertEqual(res.status_code,403)
        revoke(self.db,self.reader.key_id)
        self.assertEqual((await self.ask()).status_code,401)

    async def test_legacy_contract_during_documents_rollout(self):
        await self.put(collection="team")
        self.rt.worker.once()
        query = {"question": "Đổi size áo trơn", "collection": "team"}
        response = await self.call("POST", "search", json=query)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["hits"][0]["document_id"], "policy")
        for endpoint in ("search", "answers"):
            r = await self.call("POST", endpoint, json=dict(query, kb_ids=["team"]))
            self.assertEqual(r.status_code, 422)
        self.assertEqual((await self.call("GET", "session")).status_code, 404)
        self.assertEqual((await self.call("GET", "kbs")).status_code, 404)
        self.assertEqual((await self.call("GET", "stats", "admin")).status_code, 200)
        self.assertEqual((await self.call("DELETE", "documents/policy?revision=2")).status_code, 403)
        self.assertEqual((await self.call("DELETE", "documents/policy", "admin")).status_code, 422)
        for _ in range(2):
            removed = await self.call("DELETE", "documents/policy?revision=2", "admin")
            self.assertEqual((removed.status_code, removed.content), (204, b""))

    async def test_sources_feedback_and_health(self):
        self.assertEqual((await self.client.get("/ready")).status_code,200)
        self.assertEqual((await self.client.get("/live")).status_code,200)
        job = await self.put()
        self.assertEqual((await self.ask()).json()["sources"],[])
        self.rt.worker.once()
        self.assertEqual((await self.call("GET","jobs/"+job["job_id"],"admin")).json()["state"],"ready")
        self.assertEqual((await self.call("GET","jobs/"+job["job_id"],"b")).status_code,404)
        res = await self.ask()
        self.assertIn("x-request-id", res.headers)
        answer = res.json()
        self.assertIn("14 ngày", answer["claims"][0]["quote"])
        key = answer["sources"][0]["chunk_id"]
        self.assertEqual((await self.call("GET","chunks/"+key)).json()["document_id"],"policy")
        self.assertEqual((await self.call("GET","chunks/"+key,"b")).status_code,404)
        path = "answers/"+answer["answer_id"]+"/feedback"
        self.assertEqual((await self.call("PUT",path,json={"rating":"up"})).status_code,204)
        self.assertEqual((await self.call("PUT",path,"staff",json={"rating":"down"})).status_code,404)
        self.assertEqual((await self.call("GET","stats","a")).status_code,403)

    async def test_acl_and_revocation_while_reindexing(self):
        await self.put()
        self.rt.worker.once()
        self.assertTrue((await self.ask()).json()["sources"])
        await self.put(rev=2,groups=["secret"])
        self.assertFalse((await self.ask()).json()["sources"])
        self.rt.worker.once()
        for mode in ("lexical","dense","hybrid","graph"):
            self.assertFalse((await self.ask(mode=mode)).json()["sources"])
            self.assertTrue((await self.ask("staff",mode=mode)).json()["sources"])
            self.assertFalse((await self.ask("b",mode=mode)).json()["sources"])

    async def test_external_ids_are_not_authority(self):
        await self.put(groups=["secret"])
        self.rt.worker.once()
        secret = (await self.ask("staff")).json()["sources"][0]["chunk_id"]
        class Remote:
            name = "test"
            def candidate_ids(self,*args):
                return [secret,"fake"]
        self.rt.rag.plugins = Plugins(extra_indexes=(Remote(),))
        self.assertEqual((await self.ask()).json()["sources"],[])

    async def test_revision_and_tombstone(self):
        job = await self.put()
        self.assertEqual((await self.put())["job_id"], job["job_id"])
        await self.put(rev=2)
        for rev in (1,2):
            res = await self.call("PUT","documents/policy","admin",
                json={"title":"X","revision":rev,"text":"Different"})
            self.assertEqual(res.status_code,409)
        for _ in range(2):
            res = await self.call("DELETE","documents/policy?revision=3","admin")
            self.assertEqual(res.status_code,204)
        self.assertFalse(self.rt.worker.once())
        self.assertEqual((await self.call("GET","documents")).json(),[])
        old = await self.call("PUT","documents/policy","admin",
            json={"title":"X","revision":2,"text":"Old"})
        self.assertEqual(old.status_code,409)

    async def test_effective_dates_and_collection(self):
        await self.put(collection="team",valid_to="2026-07-01")
        self.rt.worker.once()
        self.assertFalse((await self.ask(as_of="2026-06-30")).json()["sources"])
        self.assertTrue((await self.ask(collection="team",as_of="2026-06-30")).json()["sources"])
        self.assertFalse((await self.ask(collection="team",as_of="2026-07-01")).json()["sources"])

    async def test_stream_and_chat(self):
        await self.put()
        self.rt.worker.once()
        res = await self.call("POST","answers/stream",json={"question":"Áo trơn"})
        self.assertIn("event: progress",res.text)
        self.assertIn("event: final",res.text)
        self.assertIn("14 ngày",res.text)
        first = (await self.call("POST","chat",json={"question":"Đổi size áo trơn"})).json()
        q = {"question":"Trong mấy ngày?","thread_id":first["thread_id"],"version":1,"follow_up":True}
        self.assertEqual((await self.call("POST","chat","staff",json=q)).status_code,404)
        self.assertEqual((await self.call("POST","chat",json=q)).json()["version"],2)
        self.assertEqual((await self.call("POST","chat",json=q)).status_code,409)
        pref = {"name":"search_mode","value":"dense","source":"turn2"}
        self.assertEqual((await self.call("PUT","memory",json=pref)).status_code,204)
        self.assertEqual((await self.call("DELETE","memory")).status_code,204)
        self.assertEqual((await self.call("POST","chat",json=q)).status_code,404)

    async def test_upload_and_bad_file(self):
        doc = Document()
        doc.add_paragraph("Áo trơn đổi size 7 ngày")
        buf = BytesIO()
        doc.save(buf)
        pdf = BytesIO()
        writer = PdfWriter()
        writer.add_blank_page(width=200,height=200)
        writer.write(pdf)
        for i,(name,raw,status) in enumerate([
            ("guide.docx",buf.getvalue(),202),("manual.md",b"# Title\n\ntest",202),
            ("sample.txt",b"hello",202),("bad.bin",b"abc",415),("blank.pdf",pdf.getvalue(),422)]):
            response = await self.call("PUT",f"files/doc{i}","admin",
                 data={"metadata":json.dumps({"title":name,"revision":1})},files={"file":(name,raw)})
            self.assertEqual(response.status_code,status,response.text)
        self.rt.worker.once()
        self.assertTrue((await self.ask()).json()["sources"])

    async def test_graph_cannot_cross_acl(self):
        await self.put("e1", "Xưởng Sen cung cấp MX-17",
                       facts=[{"subject":"Xưởng Sen","predicate":"cung cấp","object":"MX-17"}])
        await self.put("e2", "Xưởng Sen ở Huế", groups=["secret"],
                       facts=[{"subject":"Xưởng Sen","predicate":"ở","object":"Huế"}])
        while self.rt.worker.once():
            pass
        for actor,expected in [("a",{"e1"}),("staff",{"e1","e2"}),("b",set())]:
            res = await self.ask(actor,question="MX-17",mode="graph")
            self.assertEqual({s["document_id"] for s in res.json()["sources"]},expected)

    async def test_payload_limit_and_quota(self):
        r = await self.call("POST","answers",content=b"x"*(7*1024**2+1))
        self.assertEqual(r.status_code,413)
        self.rt.quota.maximum = 1
        self.assertEqual((await self.ask()).status_code,200)
        self.assertEqual((await self.ask()).status_code,429)

    async def test_extract_drops_diluted_match(self):
        await self.put("returns","Áo trơn chưa giặt thì được đổi.")
        await self.put("care","Giặt áo thêu bằng nước lạnh.")
        self.rt.worker.once()
        self.rt.worker.once()
        result = await self.ask(question="Giặt áo thêu")
        self.assertEqual([s["document_id"] for s in result.json()["sources"]],["care"])

    async def test_scoped_community(self):
        await self.put("e1","Xưởng Sen ở Huế",groups=["secret"],
                       facts=[dict(subject="Xưởng Sen",predicate="ở",object="Huế")])
        self.rt.worker.once()
        self.assertFalse((await self.call("GET","graph/communities")).json()["communities"])
        self.assertTrue((await self.call("GET","graph/communities","staff")).json()["communities"])
