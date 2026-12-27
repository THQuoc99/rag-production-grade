"""Publication, internal search, and anonymous public chat routes for Documents 2.0."""

from datetime import date
from typing import Literal, Annotated

from fastapi import APIRouter, Request, Response, Query
from pydantic import Field

from app.core.types import Schema, Slug
from app.db.database import Database
from app.retrieval.knowledge_search import (
    internal_citation,
    internal_search,
    public_chat,
    public_citation,
    publish,
    record_event,
    unpublish,
)


class PublishIn(Schema):
    display_title: str = Field(min_length=1, max_length=240)
    confirmed: bool


class DocSearchIn(Schema):
    question: str = Field(min_length=1, max_length=1000)
    kb_ids: list[Slug] | None = Field(default=None, max_length=20)
    domain_ids: list[Slug] | None = Field(default=None, max_length=20)
    as_of: date | None = None
    top_k: int = Field(default=5, ge=1, le=15)
    mode: Literal["hybrid", "lexical", "dense"] = "hybrid"


class CitationQuery(Schema):
    as_of: date | None = None


class PublicChatIn(Schema):
    question: str = Field(min_length=1, max_length=1000)


def router(db: Database, session):
    routes = APIRouter(prefix="/v1")

    @routes.put("/documents/{doc}/versions/{rev}/publications/{site}")
    def publish_doc(request: Request, doc: Slug, rev: int, site: Slug, body: PublishIn):
        with session(request) as (s, member):
            return publish(s, member, doc, rev, site, body.display_title, body.confirmed)

    @routes.delete("/documents/{doc}/versions/{rev}/publications/{site}", status_code=204)
    def unpublish_doc(request: Request, doc: Slug, rev: int, site: Slug):
        with session(request) as (s, member):
            unpublish(s, member, doc, rev, site)
        return Response(status_code=204)

    @routes.post("/search")
    def search_docs(request: Request, body: DocSearchIn):
        with session(request) as (s, member):
            result = internal_search(s, member, body.model_dump())
            tenant = member["tenant"]
            kb_id = body.kb_ids[0] if body.kb_ids else "all"
            record_event(
                s,
                tenant=tenant,
                kb_id=kb_id,
                channel="internal",
                status="answered" if result["hits"] else "insufficient_evidence",
            )
        return result

    @routes.get("/citations/{chunk_id}")
    def get_citation(request: Request, chunk_id: Slug, filters: Annotated[CitationQuery, Query()]):
        with session(request) as (s, member):
            return internal_citation(s, member, chunk_id, filters.as_of)

    @routes.post("/public/{site_slug}/chat")
    def chat_public(request: Request, site_slug: Slug, body: PublicChatIn):
        hook = getattr(request.app.state, "before_public_commit", None)
        return public_chat(db, site_slug, body.question, before_commit=hook)

    @routes.get("/public/{site_slug}/citations/{ref}")
    def get_public_citation(site_slug: Slug, ref: Slug):
        return public_citation(db, site_slug, ref)

    return routes
