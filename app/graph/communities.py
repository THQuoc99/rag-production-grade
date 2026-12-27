"""Local/global graph building blocks. This is not Microsoft's GraphRAG pipeline."""
from collections import defaultdict
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Edge:
    source_id: str
    subject: str
    predicate: str
    target: str


@dataclass(frozen=True)
class Community:
    entities: tuple[str, ...]
    sources: tuple[str, ...]


class Clusterer(Protocol):
    def partition(self, authorized_edges: list[Edge]) -> list[Community]: ...


class Components:
    """Deterministic connected-components baseline. Replace with Leiden for larger graphs."""
    def partition(self, authorized_edges: list[Edge]) -> list[Community]:
        adj = defaultdict(set)
        sources = defaultdict(set)
        for e in authorized_edges:
            adj[e.subject].add(e.target)
            adj[e.target].add(e.subject)
            sources[e.subject].add(e.source_id)
            sources[e.target].add(e.source_id)
        found, result = set(), []
        for seed in sorted(adj):
            if seed in found:
                continue
            todo, nodes, ids = [seed], set(), set()
            while todo:
                here = todo.pop()
                if here in found:
                    continue
                found.add(here)
                nodes.add(here)
                ids.update(sources[here])
                todo.extend(adj[here]-found)
            result.append(Community(tuple(sorted(nodes)),tuple(sorted(ids))))
        return result
