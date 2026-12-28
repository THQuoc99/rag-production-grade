"""Strict token-profile records. Validation status describes structure, not factual accuracy."""

import hashlib
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.core.types import Slug
from app.ingest.canonical import CanonicalModel, SourceLocation, SourceReference

Sha = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class SourceSlice(CanonicalModel):
    block_id: Slug
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    source_ref: SourceReference

    @model_validator(mode="after")
    def span(self):
        if self.end <= self.start:
            raise ValueError("empty source slice")
        return self


class FullBlockReference(CanonicalModel):
    source_id: Slug
    original_block_id: Slug
    content_hash: Sha
    token_count: int = Field(ge=0)


class ParentChunk(CanonicalModel):
    chunk_level: Literal["parent"] = "parent"
    parent_chunk_id: Slug
    text: str = Field(min_length=1, max_length=1_006_000)
    source_refs: list[SourceSlice] = Field(min_length=1, max_length=3000)
    token_count: int = Field(ge=0)
    deferred_expansion: bool = False


class ChunkLocator(SourceLocation):
    chunk_level: Literal["child"] = "child"
    quality_status: Literal["approved_structural_validation"] = (
        "approved_structural_validation"
    )
    source_id: Slug
    section_path: list[str] = Field(max_length=32)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    block_kind: str = Field(min_length=1, max_length=80)
    approved_source_refs: list[SourceSlice] = Field(min_length=1, max_length=3000)
    token_count: int = Field(ge=0, le=8192)
    content_hash: Sha
    strategy_version: str = Field(min_length=1, max_length=160)
    strategy: Literal[
        "whole-block",
        "atomic-adaptive",
        "atomic-reference",
        "python-statement",
        "line-aware",
        "recursive-token",
        "row-group",
        "merge-small",
    ]
    embedding_model: str = Field(min_length=1, max_length=128)
    embedding_dimensions: int = Field(gt=0, le=4096)
    parent: ParentChunk
    full_block_reference: FullBlockReference | None = None
    content_revision: int | None = Field(default=None, gt=0)
    original_block_id: Slug | None = None
    original_source_ref: SourceReference | None = None
    source_layer: Literal["approved_correction", "approved_machine"] | None = None


class ApprovedChunk(CanonicalModel):
    chunk_id: Slug
    source_id: Slug
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=1_006_000)
    locator: ChunkLocator
    input: str = Field(min_length=1, max_length=1_006_000)
    sparse_text: str = Field(min_length=1, max_length=2_012_000)
    input_sha: Sha
    parent_id: Slug

    @model_validator(mode="after")
    def coherent(self):
        if not self.text.strip() or self.end - self.start != len(self.text):
            raise ValueError("invalid chunk span")
        if self.locator.source_id != self.source_id or (
            self.locator.start,
            self.locator.end,
        ) != (self.start, self.end):
            raise ValueError("chunk/source locator mismatch")
        if self.locator.parent.parent_chunk_id != self.parent_id:
            raise ValueError("chunk/parent mismatch")
        if (
            hashlib.sha256(self.input.encode()).hexdigest() != self.input_sha
            or hashlib.sha256(self.text.encode()).hexdigest()
            != self.locator.content_hash
        ):
            raise ValueError("chunk content hash mismatch")
        return self
