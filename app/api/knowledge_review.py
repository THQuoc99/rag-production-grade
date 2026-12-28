"""Review commands reuse Documents sessions, CSRF and tenant/KB management rights."""

from typing import Annotated

from fastapi import APIRouter, Header, Query, Request
from pydantic import Field

from app.core.errors import Problem
from app.core.types import Schema, Slug
from app.db.review import enabled
from app.review import policies, service
from app.review.contract import Approve, Decision, Edit, PolicyWrite, Resolve, Suspend


class ReviewPage(Schema):
    cursor: int = Field(default=0, ge=0, le=30000)
    limit: int = Field(default=10, ge=1, le=100)


def router(session):
    routes = APIRouter(prefix="/v1")
    key_type = Annotated[Slug, Header(alias="Idempotency-Key")]

    @routes.get("/documents/{doc}/versions/{rev}/review")
    def review_document(
        request: Request, doc: Slug, rev: int, page: Annotated[ReviewPage, Query()]
    ):
        with session(request) as (s, member):
            return service.view(s, member, doc, rev, page.cursor, page.limit)

    @routes.patch("/documents/{doc}/versions/{rev}/review")
    def edit_review(
        request: Request, doc: Slug, rev: int, body: Edit, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "save", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/resolve")
    def resolve_review(
        request: Request, doc: Slug, rev: int, body: Resolve, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "resolve", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/approve")
    def approve_review(
        request: Request, doc: Slug, rev: int, body: Approve, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "approve", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/reject")
    def reject_review(
        request: Request, doc: Slug, rev: int, body: Decision, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "reject", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/suspend")
    def suspend_review(
        request: Request, doc: Slug, rev: int, body: Suspend, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "suspend", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/retry")
    def retry_review(
        request: Request, doc: Slug, rev: int, body: Decision, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "retry", body)

    @routes.post("/documents/{doc}/versions/{rev}/review/reindex")
    def reindex_review(
        request: Request, doc: Slug, rev: int, body: Approve, request_key: key_type
    ):
        with session(request) as (s, member):
            return service.perform(s, member, doc, rev, request_key, "reindex", body)

    @routes.get("/documents/{doc}/versions/{rev}/review/history")
    def review_history(
        request: Request, doc: Slug, rev: int, page: Annotated[ReviewPage, Query()]
    ):
        with session(request) as (s, member):
            scope, _, _, _ = service.version_for(s, member, doc, rev)
            rows = s.all(
                "SELECT event_id,content_revision,actor,action,reason,payload_hash,created FROM review_audit WHERE "
                + service.WHERE
                + " ORDER BY created,event_id LIMIT ? OFFSET ?",
                (*scope, page.limit + 1, page.cursor),
            )
            return {
                "items": [dict(r) for r in rows[: page.limit]],
                "next_cursor": (
                    page.cursor + page.limit if len(rows) > page.limit else None
                ),
            }

    @routes.put("/review-policies/{scope}/{scope_id}")
    def set_review_policy(
        request: Request, scope: Slug, scope_id: Slug, body: PolicyWrite
    ):
        with session(request) as (s, member):
            if not enabled(s, member["tenant"]):
                raise Problem(404, "review_not_enabled")
            return policies.write(s, member, scope, scope_id, body)

    @routes.get("/review-policies/{scope}/{scope_id}")
    def get_review_policy(request: Request, scope: Slug, scope_id: Slug):
        with session(request) as (s, member):
            if not enabled(s, member["tenant"]):
                raise Problem(404, "review_not_enabled")
            policies.check_scope(s, member, scope, scope_id)
            row = s.one(
                "SELECT scope,scope_id,mode,mandatory,version FROM review_policies WHERE tenant=? AND scope=? AND scope_id=?",
                (member["tenant"], scope, scope_id),
            )
            return (
                dict(row)
                if row
                else {
                    "scope": scope,
                    "scope_id": scope_id,
                    "mode": "smart_review",
                    "mandatory": False,
                    "version": 0,
                }
            )

    return routes
