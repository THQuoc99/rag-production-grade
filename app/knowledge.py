"""Documents API. Serve on a dedicated HTTPS host, separate from app.main."""

import os
import sqlite3

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field

from app.api.knowledge_admin import router as admin_router
from app.api.knowledge_files import router as files_router
from app.api.knowledge_membership import router as membership_router
from app.api.knowledge_publications import router as publications_router
from app.core.errors import Problem
from app.core.types import Schema, Slug
from app.db import ingestion
from app.db.database import Database
from app.db.knowledge import check_runtime, database, digest
from app.db.knowledge_access import TTL, authorized, domains, grants, login, profile
from app.ingest.objects import ObjectStore
from app.observability.runtime import RateLimit, TraceMiddleware
from app.security.limits import LimitBody

COOKIE = "__Host-documents"


class Login(Schema):
    credential: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$", repr=False)


class Domain(Schema):
    domain_id: Slug
    name: str = Field(min_length=1, max_length=120)


class KnowledgeBase(Schema):
    kb_id: Slug
    name: str
    can_read: bool
    can_manage: bool
    can_history: bool
    groups: list[Slug]


class Profile(Schema):
    user_id: Slug
    admin: bool
    csrf_token: str
    kbs: list[KnowledgeBase]
    can_manage_access: bool = False


def no_query(request: Request):
    if request.query_params and request.scope["route"].name not in {
        "preview",
        "get_citation",
        "canonical_document",
        "quality_report",
        "review_document",
        "review_history",
        "listing",
        "overview",
        "evaluations",
    }:
        raise Problem(422, "unexpected_query")


def create_app(
    db: Database | None = None,
    *,
    store: ObjectStore | None = None,
    ocr_development: bool = False,
    approved_runtimes=None,
) -> FastAPI:
    if (ocr_development or approved_runtimes) and (db is None or store is None):
        raise ValueError(
            "OCR development requires explicitly injected test infrastructure"
        )
    db = db or database(os.environ["DOCUMENTS_DATABASE"])
    check_runtime(db)
    if store is None and os.environ.get("DOCUMENTS_S3_ENDPOINT"):
        from app.ingest.s3 import configured_store

        store = configured_store()
    if store is not None:
        ingestion.check(db)
    api = FastAPI(
        title="RAG Documents",
        version="2.0",
        openapi_url=None,
        dependencies=[Depends(no_query)],
    )
    api.state.ocr_development = ocr_development
    if approved_runtimes and (store is None or db is None):
        raise ValueError("Approved embedding trial requires injected infrastructure")
    api.state.approved_runtimes = dict(approved_runtimes or {})
    api.add_middleware(
        LimitBody,
        limit=4096,
        upload_limit=7 * 1024**2 if store else None,
        review_limit=7 * 1024**2 if store else None,
    )
    api.add_middleware(TraceMiddleware)
    attempts = RateLimit(30)

    @api.exception_handler(Problem)
    async def problem(_, exc):
        return JSONResponse({"error": exc.code}, status_code=exc.status)

    @api.exception_handler(RequestValidationError)
    async def invalid(_, exc):
        return JSONResponse({"error": "invalid_request"}, status_code=422)

    @api.exception_handler(sqlite3.Error)
    async def unavailable(_, exc):
        return JSONResponse({"error": "database_unavailable"}, status_code=503)

    if db.pg:
        import psycopg

        api.add_exception_handler(psycopg.Error, unavailable)

    def session(request: Request, *, audit=False):
        return authorized(
            db,
            request.cookies.get(COOKIE, ""),
            write=request.method != "GET",
            audit=audit,
            csrf=request.headers.get("x-csrf-token", ""),
        )

    @api.get("/live")
    def live():
        return {"status": "ok"}

    @api.get("/ready")
    def ready():
        try:
            check_runtime(db)
            if store is not None:
                ingestion.check(db)
                store.check()
        except RuntimeError:
            raise Problem(503, "database_unavailable") from None
        return {"status": "ok"}

    @api.post("/v1/session", response_model=Profile)
    def sign_in(body: Login, request: Request, response: Response):
        attempts.take(request.client.host if request.client else "unknown")
        if request.headers.get("x-requested-with") != "documents":
            raise Problem(403, "invalid_login_request")
        token, result = login(db, body.credential)
        response.set_cookie(
            COOKIE, token, max_age=TTL, secure=True, httponly=True, samesite="strict"
        )
        return result

    @api.get("/v1/session", response_model=Profile)
    def current(request: Request):
        with session(request) as (s, member):
            return profile(s, member)

    @api.delete("/v1/session", status_code=204)
    def sign_out(request: Request, response: Response):
        with session(request) as (s, _):
            s.execute(
                "DELETE FROM sessions WHERE token_hash=?",
                (digest(request.cookies[COOKIE]),),
            )
        response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")

    @api.get("/v1/kbs", response_model=list[KnowledgeBase])
    def list_kbs(request: Request):
        with session(request) as (s, member):
            return grants(s, member)

    @api.get("/v1/kbs/{kb}/domains", response_model=list[Domain])
    def list_domains(kb: Slug, request: Request):
        with session(request) as (s, member):
            return domains(s, member, kb)

    @api.post("/v1/kbs/{kb}/domains", status_code=201, response_model=Domain)
    def create_domain(kb: Slug, body: Domain, request: Request):
        with session(request) as (s, member):
            return domains(s, member, kb, create=body.model_dump())

    api.include_router(membership_router(session))
    if store is not None:
        api.include_router(files_router(session, store))
        from app.api.knowledge_review import router as review_router

        api.include_router(review_router(session))
        api.include_router(publications_router(db, session))
        api.include_router(admin_router(session, store))
    return api
