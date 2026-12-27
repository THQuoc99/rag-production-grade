"""Resolve only canonical-declared source assets within an already-authorized version."""

from pydantic import ValidationError

from app.core.errors import Problem
from app.ingest.canonical import CanonicalDocument


def canonical_source(session, version, scope, source_id):
    from app.db.canonical import installed

    if not installed(session):
        raise Problem(404, "source_not_found")
    if (
        tuple(version[key] for key in ("tenant", "kb_id", "document_id", "revision"))
        != scope
    ):
        raise Problem(503, "source_scope_mismatch")
    row = session.one(
        "SELECT payload_json FROM canonical_documents WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
        scope,
    )
    if not row:
        raise Problem(404, "source_not_found")
    try:
        document = CanonicalDocument.model_validate_json(row["payload_json"])
    except ValidationError:
        raise Problem(503, "canonical_integrity_failed") from None
    if (
        document.tenant_id,
        document.kb_id,
        document.document_id,
        document.document_version,
    ) != scope or document.source_sha256 != version["sha256"]:
        raise Problem(503, "canonical_integrity_failed")
    block = next(
        (block for block in document.blocks if block.block_id == source_id), None
    )
    if block is None:
        raise Problem(404, "source_not_found")
    return document, block


def declared_asset(session, version, scope, document, asset_id):
    if asset_id == document.original_asset_id:
        return dict(version)
    declared = next(
        (asset for asset in document.derived_assets if asset.asset_id == asset_id), None
    )
    stored = session.one(
        "SELECT * FROM document_assets WHERE tenant=? AND kb_id=? AND document_id=? AND revision=? AND asset_id=?",
        (*scope, asset_id),
    )
    if not declared or not stored:
        raise Problem(404, "source_asset_not_found")
    if any(
        stored[key] != getattr(declared, key)
        for key in ("role", "format", "sha256", "size_bytes", "conversion_profile")
    ):
        raise Problem(503, "source_asset_integrity_failed")
    return dict(stored)
