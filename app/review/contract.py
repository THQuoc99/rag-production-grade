"""Strict review commands. Clients cannot supply quality outcomes, source refs, or approver IDs."""

from typing import Literal
from pydantic import Field, model_validator
from app.ingest.canonical import CanonicalModel
from app.core.types import Slug, Revision


class Reasoned(CanonicalModel):
    reason: str = Field(min_length=3, max_length=512)

    @model_validator(mode="after")
    def require_reason(self):
        if len(self.reason.strip()) < 3:
            raise ValueError("reason must contain at least three non-space characters")
        return self


class Change(Reasoned):
    block_id: Slug
    text: str | None = Field(default=None, min_length=1, max_length=1_000_000)
    irrelevant: bool = False
    reset: bool = False
    reason: str = Field(min_length=3, max_length=512)

    @model_validator(mode="after")
    def meaningful(self):
        if not self.reason.strip() or (self.reset and (self.text is not None or self.irrelevant)):
            raise ValueError("invalid correction")
        if not self.reset and self.text is None and not self.irrelevant:
            raise ValueError("empty correction")
        return self


class Edit(Reasoned):
    expected_revision: Revision
    changes: list[Change] = Field(default_factory=list, max_length=100)
    order: list[Slug] | None = Field(default=None, min_length=1, max_length=3000)
    reason: str = Field(min_length=3, max_length=512)

    @model_validator(mode="after")
    def require_change(self):
        if not self.changes and self.order is None:
            raise ValueError("correction or reading order required")
        return self


class Resolve(Reasoned):
    expected_revision: Revision
    issue_ids: list[Slug] = Field(min_length=1, max_length=1000)
    reason: str = Field(min_length=3, max_length=512)


class Approve(Reasoned):
    expected_revision: Revision
    policy_token: str = Field(pattern=r"^[0-9a-f]{64}$")
    confirmed: Literal[True]
    reason: str = Field(min_length=3, max_length=512)


class Decision(Reasoned):
    expected_revision: Revision
    reason: str = Field(min_length=3, max_length=512)


class Suspend(Decision):
    suspended: bool = True


class PolicyWrite(Reasoned):
    expected_version: int = Field(ge=0, strict=True)
    mode: Literal["automatic", "smart_review", "mandatory"]
    mandatory: bool = False
    reason: str = Field(min_length=3, max_length=512)
