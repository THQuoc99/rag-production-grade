"""Optional integrations. Only registered, trusted server code may implement these hooks."""
from dataclasses import dataclass
from typing import Protocol, Sequence
from app.core.types import Principal, SearchIn, Hit, Completion, Fact
from app.ingest.chunking import Part
from app.retrieval.planning import Planner


@dataclass(frozen=True)
class PageRegion:
    page: int
    bounds: tuple[float, float, float, float]
    text: str
    confidence: float


class LayoutParser(Protocol):
    """OCR / Docling / BIM adapter. Preserve source page and bounding box."""
    def parse(self, mime: str, content: bytes) -> Sequence[PageRegion]: ...


class Segmenter(Protocol):
    """Semantic or parent-child splitter. Return exact offsets into the supplied pages."""
    def __call__(self, pages: list[str], source_key: str, size: int, overlap: int) -> list[Part]: ...


class ExternalRetrieval(Protocol):
    """SPLADE, ColBERT, ColPali, FAISS, Qdrant or RAPTOR. Return IDs, never snippets."""
    name: str

    def candidate_ids(self, principal: Principal, query: SearchIn, limit: int) -> list[str]: ...


class Verifier(Protocol):
    """For deterministic number checks, inference models or a human policy gate."""
    def accepts(self, question: str, proposed: Completion, sources: list[Hit]) -> bool: ...


class EntityExtractor(Protocol):
    def extract(self, chunk: Part) -> list[Fact]: ...


@dataclass(frozen=True)
class Plugins:
    planner: Planner | None = None
    segmenter: Segmenter | None = None
    verifier: Verifier | None = None
    extra_indexes: tuple[ExternalRetrieval, ...] = ()
    layout_parser: LayoutParser | None = None
    entity_extractor: EntityExtractor | None = None
