from datetime import UTC, date, datetime
from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Slug = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$")]
Revision = Annotated[int, Field(strict=True, ge=1, le=2**63 - 1)]
Phrase = Annotated[str, StringConstraints(min_length=1, max_length=90)]
Question = Annotated[str, StringConstraints(min_length=2, max_length=1200)]
Role = Literal["admin", "reader"]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def no_nul(cls, v):
        if isinstance(v, str) and "\0" in v:
            raise ValueError("Invalid character")
        return v


class Fact(Schema):
    subject: Phrase
    predicate: Phrase
    object: Phrase


class Metadata(Schema):
    title: str = Field(min_length=1, max_length=240)
    collection: Slug = "default"
    revision: Revision
    groups: list[Slug] = Field(default_factory=list, max_length=40)
    facts: list[Fact] = Field(default_factory=list, max_length=100)

    valid_from: date | None = None
    valid_to: date | None = None

    @model_validator(mode="after")
    def validate_range(self):
        if self.valid_from and self.valid_to and self.valid_from >= self.valid_to:
            raise ValueError("Expected [valid_from, valid_to)")
        return self

    @field_validator("groups")
    @classmethod
    def canonical(cls, value):
        return sorted(set(value))


class DocumentIn(Metadata):
    text: str = Field(min_length=1, max_length=1_000_000)


class SearchIn(Schema):
    question: Question
    as_of: date = Field(default_factory=lambda: datetime.now(UTC).date())
    collection: Slug = "default"
    top_k: int = Field(5, ge=1, le=15)
    mode: Literal["lexical", "dense", "hybrid", "graph"] = "hybrid"


class Hit(Schema):
    chunk_id: str
    document_id: str
    revision: int
    title: str
    page: int
    start: int
    end: int
    text: str
    channels: list[str]


class SearchOut(Schema):
    hits: list[Hit]
    mode: str
    reranker: str


class Claim(Schema):
    text: str = Field(min_length=1, max_length=4000)
    chunk_id: str = Field(min_length=1, max_length=64)
    quote: str = Field(min_length=1, max_length=4000)


class Completion(Schema):
    claims: list[Claim] = Field(max_length=10)


class AnswerOut(Completion):
    answer_id: str
    status: Literal["extracted", "generated", "insufficient_evidence"]
    sources: list[Hit]


class Vote(Schema):
    rating: Literal["up", "down"]


class JobOut(Schema):
    job_id: str
    document_id: str
    revision: int
    state: str
    attempts: int
    error: str | None


class DocumentOut(Schema):
    document_id: str
    revision: int
    title: str
    collection: str
    state: str
    updated: float


@dataclass(frozen=True)
class Principal:
    key_id: str
    tenant: str
    role: Role
    groups: tuple[str, ...]


@dataclass
class Candidate:
    hit: Hit
    fusion: float = 0.0
    cosine: float | None = None
    rank_score: float = 0.0
    channels: set[str] = field(default_factory=set)
