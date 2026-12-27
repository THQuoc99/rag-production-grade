"""Validate and persist immutable assets produced by an isolated parser."""

import base64
import hashlib
import json
import time
from uuid import uuid4

from app.core.errors import Problem
from app.ingest.objects import verify


def unpack(parsed, canonical):
    assets = canonical.derived_assets
    encoded = parsed.get("derived_content_base64")
    if not assets:
        if encoded is not None:
            raise Problem(422, "derived_asset_mismatch")
        return None
    if len(assets) != 1 or not isinstance(encoded, str):
        raise Problem(422, "derived_asset_mismatch")
    try:
        content = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError):
        raise Problem(422, "derived_asset_mismatch") from None
    asset = assets[0]
    if (
        not content
        or len(content) != asset.size_bytes
        or hashlib.sha256(content).hexdigest() != asset.sha256
        or not content.startswith(b"PK\x03\x04")
    ):
        raise Problem(422, "derived_asset_mismatch")
    return asset, content


def put(worker, scope, asset, content):
    if not asset.asset_id.startswith("derived:"):
        raise Problem(422, "derived_asset_mismatch")
    suffix = asset.asset_id.removeprefix("derived:")
    key = (
        f"{worker.prefix}{scope[0]}/kb/{scope[1]}/documents/{scope[2]}/"
        f"revisions/{scope[3]}/derived/{int(time.time())}_{suffix}_{uuid4().hex}.docx"
    )
    worker.store.put(worker.store.originals, key, content)
    version = {
        "storage_profile_id": worker.store.profile,
        "bucket": worker.store.originals,
        "size_bytes": asset.size_bytes,
        "sha256": asset.sha256,
    }
    verify(worker.store, worker.store.originals, key, version)
    return key


def insert(s, worker, scope, asset, key):
    s.execute(
        """INSERT INTO document_assets VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            *scope,
            asset.asset_id,
            asset.role,
            asset.format,
            asset.sha256,
            asset.size_bytes,
            worker.store.profile,
            worker.store.originals,
            key,
            asset.conversion_profile,
            json.dumps(asset.warnings, ensure_ascii=False),
        ),
    )
