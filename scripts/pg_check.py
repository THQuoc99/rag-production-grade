"""Optional integration check. Use only a fresh, isolated CI database."""
import os
from uuid import uuid4

from app.bootstrap import resources
from app.core.config import Settings
from app.core.types import DocumentIn, SearchIn
from app.db.access import issue, authenticate
from app.db.database import Database
from app.db.documents import enqueue, delete


def main():
    cfg = Settings(database=os.environ["TEST_PG_DSN"],inline_worker=False,
                   generator="extract",embedder="hash",reranker="lexical")
    db = Database(cfg)
    if not db.pg:
        raise ValueError("Expected a PostgreSQL DSN")
    db.check()
    tenant = uuid4().hex
    allowed = authenticate(db, issue(db,tenant,"admin",[])[1])
    denied = authenticate(db, issue(db,tenant,"reader",[])[1])
    doc = DocumentIn(title="Policy",text="đổi size áo trơn",groups=["private"],revision=1)
    with resources(cfg) as rt:
        enqueue(db,allowed,"doc",doc,[doc.text])
        rt.worker.once()
        for mode in ("lexical","dense","hybrid"):
            q = SearchIn(question="đổi size áo trơn",mode=mode)
            assert rt.rag.search(allowed,q).hits
            assert not rt.rag.search(denied,q).hits
        delete(db,allowed,"doc",2)
        assert not rt.rag.search(allowed,q).hits


if __name__ == "__main__":
    main()
