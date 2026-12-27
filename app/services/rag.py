import time
from uuid import uuid4

from app.core.errors import Problem
from app.core.text import codes
from app.core.types import AnswerOut, Hit, Principal, SearchIn, SearchOut
from app.db.access import check_key
from app.db.database import Database
from app.providers.embeddings import Embedder, unit
from app.providers.models import Generator
from app.retrieval.index import Index
from app.retrieval.rank import Reranker, coverage, fuse, pack, mmr
from app.retrieval.planning import queries
from app.retrieval.cache import QueryCache
from app.plugins.ports import Plugins
from app.observability.runtime import span


class RagService:
    def __init__(self, db: Database, embedder: Embedder, generator: Generator, reranker: Reranker,
                 plugins: Plugins = Plugins()):
        self.plugins = plugins
        self.cache = QueryCache(db.cfg.cache_seconds)
        self.db, self.cfg = db, db.cfg
        self.embedder, self.generator, self.reranker = embedder, generator, reranker

    def _verify(self, user: Principal, q: SearchIn, hits: list[Hit]):
        with self.db.session() as s:
            check_key(s, user)
            Index(s, user, q.collection, q.as_of).assert_current(hits)

    def search(self, user: Principal, q: SearchIn) -> SearchOut:
        n = self.cfg.top_candidates
        channels, cosines = {}, {}
        lexical_queries, dense_queries = queries(q, self.plugins.planner)
        vectors = []
        if q.mode != "lexical":
            with span("embed"):
                for question in dense_queries:
                    key = self.cache.key(user, self.cfg.profile, question)
                    vector = self.cache.get(key)
                    if vector is None:
                        vector = unit(self.embedder.embed([question])[0], self.cfg.dimensions)
                        self.cache.set(key, vector)
                    vectors.append(vector)
        extra = {}
        if q.mode in ("hybrid", "graph"):
            for plugin in self.plugins.extra_indexes:
                extra["external:" + plugin.name] = plugin.candidate_ids(user, q, n)[:n]
        with span("retrieve"), self.db.session() as s:
            check_key(s, user)
            index = Index(s, user, q.collection, q.as_of)
            if q.mode != "dense":
                for i, text in enumerate(lexical_queries):
                    channels["lexical" if not i else f"rewrite:{i}"] = index.lexical(text, n)
            for i, vector in enumerate(vectors):
                dense = index.dense(vector, n)
                cosines.update({h.chunk_id: score for h, score in dense})
                channels["dense" if not i else f"expansion:{i}"] = [
                    h for h, score in dense if score >= self.cfg.min_cosine]
            if q.mode == "graph":
                channels["graph"] = index.graph(q.question, n)
            for channel, ids in extra.items():
                channels[channel] = index.resolve(ids)

        required = codes(q.question)
        shortlist = []
        for c in fuse(channels, cosines):
            text = c.hit.title + " " + c.hit.text
            if required and not required.issubset(codes(text)) and "graph" not in c.channels:
                continue
            shortlist.append(c)
        with span("rerank"):
            ranked = self.reranker.order(q.question, shortlist[:self.cfg.rerank_n])
            ranked = mmr(ranked, self.cfg.mmr_weight)
        hits = pack(ranked, q.top_k, self.cfg.context_chars)
        self._verify(user, q, hits)
        return SearchOut(hits=hits, mode=q.mode, reranker=self.cfg.reranker)

    def answer(self, user: Principal, q: SearchIn) -> AnswerOut:
        hits = self.search(user, q).hits
        if self.cfg.generator == "extract":
            hits = [h for h in hits if coverage(q.question, h) >= self.cfg.min_coverage
                    or "graph" in h.channels]
            # In extract mode a complete lexical match beats a partial match. Preserve
            # graph evidence, which can answer a second hop without lexical overlap.
            if any(coverage(q.question, h) == 1.0 for h in hits):
                hits = [h for h in hits if coverage(q.question, h) == 1.0 or "graph" in h.channels]
        evidence = {h.chunk_id: h for h in hits}
        with span("generate"):
            result = self.generator.generate(q.question, hits) if hits else None
        claims = result.claims if result else []
        # A fabricated ID or invented quotation invalidates the entire completion.
        # This is a provenance check, not a semantic entailment guarantee.
        if any(c.chunk_id not in evidence or c.quote not in evidence[c.chunk_id].text for c in claims):
            claims = []
        elif claims and self.plugins.verifier and not self.plugins.verifier.accepts(q.question, result, hits):
            claims = []
        used = {c.chunk_id for c in claims}
        sources = [h for h in hits if h.chunk_id in used]
        status = "extracted" if self.cfg.generator == "extract" else "generated"
        result = AnswerOut(answer_id=uuid4().hex,
                           status=status if claims else "insufficient_evidence",
                           claims=claims, sources=sources)
        with self.db.session(write=True) as s:
            check_key(s, user)
            # Reject the whole answer even if the revoked source wasn't cited explicitly.
            Index(s, user, q.collection, q.as_of).assert_current(hits)
            if s.scoped:
                s.execute("RESET ROLE")
            s.execute("INSERT INTO responses(answer_id,key_id,status,created) VALUES(?,?,?,?)",
                      (result.answer_id, user.key_id, result.status, time.time()))
        return result

    def feedback(self, user: Principal, answer_id: str, rating: str):
        with self.db.session(write=True) as s:
            check_key(s, user)
            changed = s.execute("UPDATE responses SET rating=? WHERE key_id=? AND answer_id=?",
                                (rating, user.key_id, answer_id)).rowcount
            if not changed:
                raise Problem(404, "answer_not_found")
