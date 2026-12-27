"""Tests never connect to the developer database or an external model."""
import tempfile
import unittest
from pathlib import Path

from app.core.config import Settings
from app.db.access import issue, authenticate
from app.db.database import Database
from app.db.schema import migrate
from app.bootstrap import resources


def setup_case(test):
    root = tempfile.TemporaryDirectory()
    test.addCleanup(root.cleanup)
    test.cfg = Settings(_env_file=None, database="sqlite:///" + str(Path(root.name)/"test.db"),
                        embedder="hash", generator="extract", dimensions=384, reranker="lexical",
                        inline_worker=False, max_requests=1000, log_level="WARNING",
                        min_cosine=0.22, min_coverage=0.4, docs=True)
    test.db = Database(test.cfg)
    migrate(test.db)
    test.tokens = {}
    for name, tenant, role, group in [
        ("admin","one","admin",[]),("a","one","reader",[]),
        ("staff","one","reader",["secret"]),("b","two","admin",[])]:
        test.tokens[name] = issue(test.db, tenant, role, group)[1]
    test.admin = authenticate(test.db, test.tokens["admin"])
    test.reader = authenticate(test.db, test.tokens["a"])


class DBCase(unittest.TestCase):
    def setUp(self):
        setup_case(self)
        self.rt = self.enterContext(resources(self.cfg))
