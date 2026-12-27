from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

from app.connectors.sync import sync, JsonlLog
from app.core.errors import Problem, ProviderError
from app.core.types import DocumentIn, SearchIn, Completion, Claim
from app.db.documents import enqueue, delete, job_status
from app.db.database import Database
from app.db.schema import migrate
from tests.support import DBCase


class Jobs(DBCase):
    def put(self, revision, **more):
        doc = DocumentIn(title="Đổi size",text="Áo trơn đổi size",revision=revision,**more)
        return enqueue(self.db,self.admin,"policy",doc,[doc.text])

    def test_concurrent_enqueues(self):
        with ThreadPoolExecutor(4) as pool:
            ids = [job.job_id for job in pool.map(self.put,[1]*6)]
        self.assertEqual(len(set(ids)),1)

    def test_lost_owner(self):
        job = self.put(1)
        stale = self.rt.worker.claim()
        with self.db.session(write=True) as s:
            s.execute("UPDATE jobs SET wake_at=0")
        current = self.rt.worker.claim()
        self.rt.worker.index(stale)
        self.assertEqual(job_status(self.db,self.admin,job.job_id).state,"running")
        self.rt.worker.index(current)
        self.assertEqual(job_status(self.db,self.admin,job.job_id).state,"ready")

    def test_delete_in_flight(self):
        job = self.put(1)
        stale = self.rt.worker.claim()
        delete(self.db,self.admin,"policy",2)
        self.rt.worker.index(stale)
        self.assertEqual(job_status(self.db,self.admin,job.job_id).state,"superseded")
        self.assertEqual(self.rt.rag.search(self.reader,SearchIn(question="Áo trơn")).hits,[])

    def test_retry_and_recovery(self):
        job = self.put(1)
        original = self.rt.worker.embedder
        self.rt.worker.embedder = Mock()
        self.rt.worker.embedder.embed.side_effect = ProviderError()
        self.rt.worker.once()
        self.assertEqual(job_status(self.db,self.admin,job.job_id).state,"queued")
        self.rt.worker.embedder = original
        with self.db.session(write=True) as s:
            s.execute("UPDATE jobs SET wake_at=0")
        self.rt.worker.once()
        state = job_status(self.db,self.admin,job.job_id)
        self.assertEqual((state.state,state.attempts),("ready",2))

    def test_invalid_fact_quarantine(self):
        job = self.put(1,facts=[dict(subject="X",predicate="at",object="Y")])
        self.rt.worker.once()
        self.assertEqual(job_status(self.db,self.admin,job.job_id).error,"edge_without_source")

    def test_migration_guard(self):
        migrate(self.db)
        with self.assertRaises(RuntimeError):
            migrate(Database(self.cfg.model_copy(update={"dimensions": 1024})))

    def test_unsupported_claim(self):
        self.put(1)
        self.rt.worker.once()
        self.rt.rag.generator = Mock()
        self.rt.rag.generator.generate.return_value = Completion(claims=[
            Claim(text="Sai",quote="đổi size",chunk_id="untrusted")])
        result = self.rt.rag.answer(self.reader,SearchIn(question="đổi size"))
        self.assertEqual(result.status,"insufficient_evidence")

    def test_delete_during_generation(self):
        self.put(1)
        self.rt.worker.once()
        def generate(q,hits):
            delete(self.db,self.admin,"policy",2)
            return Completion(claims=[])
        self.rt.rag.generator = Mock(generate=generate)
        with self.assertRaisesRegex(Problem,"sources_changed"):
            self.rt.rag.answer(self.reader,SearchIn(question="đổi size"))

    def test_checkpoint(self):
        src = JsonlLog("catalog",Path("examples/events.jsonl"))
        self.assertEqual(sync(self.db,self.admin,src,limit=2),2)
        self.assertEqual(sync(self.db,self.admin,src),2)
        self.assertEqual(sync(self.db,self.admin,src),0)
        with self.assertRaises(Problem):
            sync(self.db,self.reader,src)
