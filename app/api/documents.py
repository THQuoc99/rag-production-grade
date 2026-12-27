from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Query, Response, UploadFile
from pydantic import ValidationError

from app.api.deps import Admin, Services, User
from app.core.errors import Problem
from app.core.types import DocumentIn, DocumentOut, Hit, JobOut, Metadata, Slug
from app.db import documents
from app.db.access import check_key
from app.ingest.parse import MAX_FILE, parse_file
from app.retrieval.index import Index

router = APIRouter(prefix="/v1", tags=["Documents"])


@router.put("/documents/{doc}", status_code=202)
def upsert(doc: Slug, body: DocumentIn, user: Admin, rt: Services) -> JobOut:
    return documents.enqueue(rt.db, user, doc, body, [body.text])


@router.put("/files/{doc}", status_code=202)
def upload(doc: Slug, file: UploadFile, metadata: Annotated[str, Form()], user: Admin, rt: Services) -> JobOut:
    """Multipart file + metadata as a JSON string, e.g. {"title":"Manual","revision":1}."""
    try:
        meta = Metadata.model_validate_json(metadata)
    except ValidationError as err:
        raise Problem(422, "invalid_metadata") from err
    raw = file.file.read(MAX_FILE+1)
    layout = rt.rag.plugins.layout_parser
    if layout is not None:
        if not raw or len(raw) > MAX_FILE:
            raise Problem(413, "file_size")
        regions = layout.parse(file.content_type or "", raw)
        if not regions or any(not 1 <= r.page <= 300 for r in regions):
            raise Problem(422, "invalid_layout")
        pages = [""] * max(r.page for r in regions)
        for region in regions:
            pages[region.page - 1] += region.text + "\n"
    else:
        pages = parse_file(file.filename or "", raw)
    return documents.enqueue(rt.db, user, doc, meta, pages)


@router.get("/documents")
def listing(user: User, rt: Services, collection: Slug = "default", as_of: date | None = None,
            after: Slug | None = None, limit: int = Query(50, ge=1, le=100)) -> list[DocumentOut]:
    return documents.list_docs(rt.db, user, collection, after or "", limit, as_of)


@router.delete("/documents/{doc}", status_code=204)
def remove(doc: Slug, user: Admin, rt: Services, revision: int = Query(ge=1, le=2**63-1)):
    documents.delete(rt.db, user, doc, revision)
    return Response(status_code=204)


@router.get("/jobs/{job_id}")
def status(job_id: Slug, user: Admin, rt: Services) -> JobOut:
    return documents.job_status(rt.db, user, job_id)


@router.get("/chunks/{chunk_id}")
def source(chunk_id: Slug, user: User, rt: Services, collection: Slug = "default",
           as_of: date | None = None) -> Hit:
    with rt.db.session() as s:
        check_key(s, user)
        return Index(s, user, collection, as_of).get_chunk(chunk_id)


@router.get("/graph/communities", tags=["Graph"])
def graph_view(user: User, rt: Services, collection: Slug = "default",
               as_of: date | None = None, limit: int = Query(250, ge=1, le=1000)):
    """Connected components computed after ACL filtering. Source IDs refer to chunks."""
    from app.graph.communities import Components
    with rt.db.session() as s:
        check_key(s,user)
        edges = Index(s,user,collection,as_of).visible_edges(limit+1)
    return {"truncated":len(edges)>limit, "communities":Components().partition(edges[:limit])}
