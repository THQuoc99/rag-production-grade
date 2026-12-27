"""Retrieval text may contain headings. Quoted passages always use original offsets."""
import re
from bisect import bisect_right
from collections import defaultdict

from app.core.errors import Problem


def contextualize(title, pages, parts):
    headings = defaultdict(list)
    for page, text in enumerate(pages, 1):
        stack = []
        for match in re.finditer(r"^(#{1,6})[ \t]+(.{1,150})$", text, re.MULTILINE):
            level = len(match.group(1))
            stack = [(l,t) for l,t in stack if l < level] + [(level,match.group(2))]
            headings[page].append((match.start(), " / ".join(t for _,t in stack)))
    result = []
    for part in parts:
        if (not 1 <= part.page <= len(pages) or not 0 <= part.start < part.end <= len(pages[part.page-1])
                or pages[part.page-1][part.start:part.end] != part.text):
            raise Problem(422, "invalid_chunk_offsets")
        items = headings[part.page]
        loc = bisect_right(items, part.start, key=lambda entry: entry[0])
        path = items[loc - 1][1] if loc else ""
        result.append("\n".join(filter(None, [title, path, part.text])))
    return result


def late_pool(token_vectors: list[list[float]], spans: list[tuple[int, int]]):
    """Mean pooling for a long-context encoder exposing individual token vectors."""
    if not token_vectors or not token_vectors[0] or len({len(v) for v in token_vectors}) != 1:
        raise ValueError("Inconsistent token embeddings")
    pooled = []
    for start, end in spans:
        if not 0 <= start < end <= len(token_vectors):
            raise ValueError("Invalid token boundaries")
        pooled.append([sum(values)/(end-start) for values in zip(*token_vectors[start:end], strict=True)])
    return pooled
