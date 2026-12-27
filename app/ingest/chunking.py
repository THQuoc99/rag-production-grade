from dataclasses import dataclass
from hashlib import sha256

from app.core.errors import Problem
from app.core.text import normalize
from app.core.types import Fact


@dataclass(frozen=True)
class Part:
    chunk_id: str
    page: int
    start: int
    end: int
    text: str


def split_pages(pages: list[str], source_key: str, size: int, overlap: int) -> list[Part]:
    """Offsets refer to the extracted page, measured in Unicode code points."""
    parts = []
    for page, text in enumerate(pages, 1):
        pos = 0
        while pos < len(text):
            end = min(len(text), pos + size)
            if end < len(text):
                for sep in ("\n\n", "\n", ". ", "? ", "! ", " "):
                    at = text.rfind(sep, pos + size // 2, end)
                    if at != -1:
                        end = at + len(sep)
                        break
            span = text[pos:end]
            clean = span.strip()
            if clean:
                start = pos + len(span) - len(span.lstrip())
                identity = f"{source_key}:{page}:{start}:{clean}"
                digest = sha256(identity.encode()).hexdigest()[:32]
                parts.append(Part(digest, page, start, start + len(clean), clean))
            if end == len(text):
                break
            pos = max(pos + 1, end - overlap)
    if not parts or len(parts) > 3000:
        raise Problem(422, "invalid_chunk_count")
    return parts


def anchor_edges(facts: list[Fact], parts: list[Part]):
    """Only index curator-provided edges grounded in a single source passage."""
    if not facts:
        return []
    texts = [(p.chunk_id, " " + normalize(p.text) + " ") for p in parts]
    edges = set()
    for fact in facts:
        src, pred, dst = map(normalize, (fact.subject, fact.predicate, fact.object))
        if (not all((src, pred, dst)) or src == dst
                or max(len(src.split()), len(dst.split())) > 6):
            raise Problem(422, "invalid_graph_edge")
        for chunk_id, text in texts:
            if all(" " + fragment + " " in text for fragment in (src, pred, dst)):
                edges.add((chunk_id, src, pred, dst))
                break
        else:
            raise Problem(422, "edge_without_source")
    return sorted(edges)
