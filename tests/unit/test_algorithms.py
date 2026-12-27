import unittest

from app.core.types import Principal, SearchIn
from app.core.text import terms, codes
from app.retrieval.rank import fuse, mmr, pack
from app.retrieval.cache import QueryCache
from app.retrieval.planning import Plan, AliasPlanner, queries
from app.graph.communities import Components, Edge
from app.ingest.chunking import split_pages
from app.ingest.context import contextualize, late_pool
from app.evaluation.metrics import retrieval, paired_interval, cost_per_resolution
from app.evaluation.quality import swap_judge, ReviewedPair, training_pairs
from tests.contracts.test_models import sample


class Algorithms(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(terms("ĐÀ NẴNG"),["da","nang"])
        self.assertEqual(codes("đặt MX-17 và D07"),{"mx-17","d07"})

    def test_rrf_unique(self):
        a,b,c = map(sample,"abc")
        fused = fuse({"dense":[a,b],"lexical":[c,b,b]}, {})
        self.assertEqual(fused[0].hit.chunk_id,"b")
        self.assertAlmostEqual(fused[0].fusion,2/62)
        self.assertEqual(len(pack(fused,3,300)),1)

    def test_diverse(self):
        a,b,c = map(sample,"abc")
        c.text = "Another topic"
        candidates = fuse({"dense":[a,b,c]}, {})
        self.assertEqual(mmr(candidates,0.5)[1].hit.chunk_id,"c")
        self.assertFalse(pack(candidates,1,1))

    def test_offsets(self):
        pages = ["# Mẫu áo\n" + "Đây là tài liệu. "*50, "   Trang hai   "]
        chunks = split_pages(pages,"one/a/1",190,40)
        enriched = contextualize("Tài liệu",pages,chunks)
        self.assertIn("Mẫu áo",enriched[1])
        self.assertEqual(chunks[-1].page,2)
        for item in chunks:
            self.assertEqual(item.text,pages[item.page-1][item.start:item.end])
            self.assertLessEqual(len(item.text),190)

    def test_late(self):
        self.assertEqual(late_pool([[1,2],[3,4]],[(0,2)]),[[2,3]])
        with self.assertRaises(ValueError):
            late_pool([[1]],[(0,2)])

    def test_rewrite_guard(self):
        q = SearchIn(question="Không ship MX-17")
        self.assertEqual(len(queries(q,AliasPlanner({"ship":"giao hàng"}))[0]),2)
        class Bad:
            def plan(self,q):
                return Plan(("ship MX-17","Không ship MX-71"),"Không ship MX-17")
        lexical,dense = queries(q,Bad())
        self.assertEqual(lexical,[q.question])
        self.assertEqual(len(dense),2)

    def test_cache_scope(self):
        cache = QueryCache(10)
        a = Principal("one","a","reader",())
        b = Principal("two","a","reader",())
        k = cache.key(a,"v1","q")
        cache.set(k,[0.1])
        self.assertIsNone(cache.get(cache.key(b,"v1","q")))
        self.assertEqual(cache.get(k),[0.1])
        cache.forget(a)
        self.assertIsNone(cache.get(k))

    def test_graph(self):
        groups = Components().partition([Edge("1","A","near","B"),Edge("2","B","near","C"),
                                         Edge("3","X","near","Y")])
        self.assertEqual(groups[0].entities,("A","B","C"))
        self.assertEqual(groups[0].sources,("1","2"))

    def test_benchmark(self):
        result = retrieval(["b","a","d"],{"a","c"},3)
        self.assertEqual(result["recall"],0.5)
        self.assertAlmostEqual(result["ndcg"],0.38685,4)
        self.assertEqual(paired_interval([1,1],repetitions=10),(1,1))
        self.assertAlmostEqual(cost_per_resolution(2000,300,1,1,4,0),0.0032)

    def test_judge_position_bias(self):
        class Judge:
            def choose(self,*args):
                return "A"
        self.assertEqual(swap_judge(Judge(),"q","a","b"),"tie")

    def test_holdout(self):
        self.assertEqual(training_pairs([ReviewedPair("a","p","n",True,"1","train"),
                                         ReviewedPair("a","p","n",True,"2","test")]),[])
