"""All ranking channels share the same tenant, collection, ACL and revision predicate."""
from app.core.errors import Problem
from app.core.text import graph_phrases, terms, codes
from app.core.types import Hit, Principal
from app.db.access import permitted
from app.db.rls import restrict
from app.db.database import Session, encode_vector

_FIELDS = """c.chunk_id,c.document_id,c.revision,d.title,c.page,c.start_pos,c.end_pos,c.body"""
_JOIN = """FROM chunks c JOIN documents d ON d.tenant=c.tenant AND d.document_id=c.document_id
           AND d.revision=c.revision"""


def hit(row) -> Hit:
    return Hit(chunk_id=row["chunk_id"], document_id=row["document_id"], revision=row["revision"],
               title=row["title"], page=row["page"], start=row["start_pos"], end=row["end_pos"],
               text=row["body"], channels=[])


class Index:
    def __init__(self, s: Session, user: Principal, collection: str, as_of=None):
        restrict(s, user)
        self.s = s
        self.where, self.args = permitted(user, collection, as_of)

    def lexical(self, query: str, n: int) -> list[Hit]:
        words = terms(query)
        if not words:
            return []
        if self.s.pg:
            # Tokens are sanitized alphanumeric text. Values remain bound parameters.
            tsquery = " | ".join(" ".join(word.split("-")).replace(" ", " & ") for word in words)
            rows = self.s.all(f"""SELECT {_FIELDS}, ts_rank_cd(to_tsvector('simple',c.terms),q) AS score
                {_JOIN} CROSS JOIN to_tsquery('simple',?) AS q
                WHERE {self.where} AND to_tsvector('simple',c.terms) @@ q
                ORDER BY score DESC,c.chunk_id LIMIT ?""", [tsquery, *self.args, n])
        else:
            expr = " OR ".join(f'"{t}"' for t in words)
            rows = self.s.all(f"""SELECT {_FIELDS} {_JOIN}
                JOIN terms_fts ON terms_fts.rowid=c.rowid WHERE {self.where} AND terms_fts MATCH ?
                ORDER BY bm25(terms_fts), c.chunk_id LIMIT ?""", [*self.args, expr, n])
        return [hit(row) for row in rows]

    def dense(self, vector: list[float], n: int) -> list[tuple[Hit, float]]:
        encoded = encode_vector(vector, self.s.pg)
        if self.s.pg:
            rows = self.s.all(f"""SELECT {_FIELDS}, c.embedding <=> CAST(? AS vector) AS distance
                {_JOIN} WHERE {self.where} ORDER BY c.embedding <=> CAST(? AS vector) LIMIT ?""",
                              [encoded, *self.args, encoded, n])
            return [(hit(r), 1.0 - float(r["distance"])) for r in rows]
        rows = self.s.all(f"""SELECT {_FIELDS},vec_dot(c.embedding,?) AS score
            {_JOIN} WHERE {self.where} ORDER BY score DESC,c.chunk_id LIMIT ?""",
                          [encoded, *self.args, n])
        return [(hit(r), float(r["score"])) for r in rows]

    def graph(self, query: str, n: int) -> list[Hit]:
        """Bounded two-hop traversal. Every result is an accessible evidence chunk."""
        required = codes(query)
        frontier = required or set(graph_phrases(query))
        seen = set()
        found = {}
        for depth in range(2):
            if not frontier or len(found) >= n:
                break
            values = sorted(frontier)[:280]
            marks = ",".join("?" for _ in values)
            rows = self.s.all(f"""SELECT {_FIELDS},e.src,e.dst {_JOIN}
                    JOIN edges e ON e.chunk_id=c.chunk_id WHERE {self.where}
                    AND (e.src IN ({marks}) OR e.dst IN ({marks}))
                    ORDER BY c.chunk_id,e.src,e.dst LIMIT ?""",
                              [*self.args, *values, *values, 4*n])
            seen.update(frontier)
            frontier = set()
            for row in rows:
                if depth == 0 and not required.issubset(codes(row["body"])):
                    continue
                found.setdefault(row["chunk_id"], hit(row))
                frontier.update([row["src"], row["dst"]])
            frontier -= seen
        return list(found.values())[:n]

    def assert_current(self, hits: list[Hit]):
        if not hits:
            return
        ids = {h.chunk_id for h in hits}
        marks = ",".join("?" for _ in ids)
        rows = self.s.all(f"""SELECT c.chunk_id {_JOIN}
            WHERE {self.where} AND c.chunk_id IN ({marks})""", [*self.args, *ids])
        if {r["chunk_id"] for r in rows} != ids:
            raise Problem(409, "sources_changed_retry")

    def get_chunk(self, chunk_id: str) -> Hit:
        row = self.s.one(f"SELECT {_FIELDS} {_JOIN} WHERE {self.where} AND c.chunk_id=?",
                         [*self.args, chunk_id])
        if not row:
            raise Problem(404, "chunk_not_found")
        return hit(row)

    def resolve(self, ids: list[str]) -> list[Hit]:
        """Materialize untrusted candidate IDs only through the canonical permission predicate."""
        if not ids:
            return []
        marks = ",".join("?" for _ in ids)
        rows = self.s.all(f"SELECT {_FIELDS} {_JOIN} WHERE {self.where} AND c.chunk_id IN ({marks})",
                          [*self.args,*ids])
        valid = {row["chunk_id"]: hit(row) for row in rows}
        return [valid[key] for key in dict.fromkeys(ids) if key in valid]

    def visible_edges(self, limit: int):
        from app.graph.communities import Edge
        rows = self.s.all(f"""SELECT c.chunk_id,e.src,e.predicate,e.dst {_JOIN}
            JOIN edges e ON e.chunk_id=c.chunk_id WHERE {self.where}
            ORDER BY c.chunk_id,e.src,e.predicate,e.dst LIMIT ?""", [*self.args,limit])
        return [Edge(row["chunk_id"],row["src"],row["predicate"],row["dst"]) for row in rows]
