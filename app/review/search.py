"""Approved-only search/citations; the legacy Documents path is retained for unenrolled tenants."""

import json
import secrets
import time
from datetime import date

from app.core.errors import Problem
from app.db.review import enabled, installed
from app.ingest.txt import today
from app.retrieval.knowledge_search import (
    CITATION_TTL,
    _extract_public_answer,
    _internal_visible_versions,
    _score_chunks,
    record_event,
)
from app.review.policies import effective

JOIN_HEAD = """ JOIN review_index_heads i ON
    (i.tenant,i.kb_id,i.document_id,i.revision,i.content_revision,i.policy_token,i.profile)=
    (c.tenant,c.kb_id,c.document_id,c.revision,c.content_revision,c.policy_token,c.profile) """
JOIN_VERSION = """ JOIN doc_versions v ON (v.tenant,v.kb_id,v.document_id,v.revision)=
    (c.tenant,c.kb_id,c.document_id,c.revision)
    JOIN doc_heads h ON (h.tenant,h.kb_id,h.document_id)=(c.tenant,c.kb_id,c.document_id) """
DATE_FILTER = " AND h.deleted=0 AND h.review_suspended=0 AND v.valid_from<=? AND (v.valid_to IS NULL OR v.valid_to>?)"


def hit(row, as_of):
    return {
        "document_id": row["document_id"],
        "revision": row["revision"],
        "content_revision": row["content_revision"],
        "chunk_id": row["chunk_id"],
        "locator": dict(json.loads(row["locator_json"]), as_of=as_of),
        "text": row["body"],
    }


def internal_rows(s, member, body):
    when = (body["as_of"] or date.fromisoformat(today())).isoformat()
    versions = _internal_visible_versions(
        s,
        member,
        kb_ids=body.get("kb_ids"),
        domain_ids=body.get("domain_ids"),
        target_date=when,
    )
    rows = []
    for v in versions:
        rows.extend(
            s.all(
                """SELECT c.* FROM review_chunks c WHERE
            tenant=? AND kb_id=? AND document_id=? AND revision=?
            AND content_revision=? AND policy_token=? AND profile=?""",
                (
                    v["tenant"],
                    v["kb_id"],
                    v["document_id"],
                    v["revision"],
                    v["content_revision"],
                    v["policy_token"],
                    v["index_profile"],
                ),
            )
        )
    return rows, when


def internal_search(s, member, body):
    rows, when = internal_rows(s, member, body)
    selected = _score_chunks(body["question"], rows, body["mode"], body["top_k"])
    return {
        "executed_mode": body["mode"],
        "degraded_reason": None,
        "hits": [hit(r, when) for r in selected],
    }


def internal_citation(s, member, chunk_id, as_of=None):
    when = as_of.isoformat() if as_of else today()
    row = s.one(
        "SELECT c.*,v.kind FROM review_chunks c"
        + JOIN_HEAD
        + JOIN_VERSION
        + " WHERE c.tenant=? AND c.chunk_id=?"
        + DATE_FILTER,
        (member["tenant"], chunk_id, when, when),
    )
    if not row:
        raise Problem(404, "citation_not_found")
    grant = s.one(
        """SELECT 1 FROM kb_grants WHERE tenant=? AND user_id=? AND kb_id=?
        AND (can_read=1 OR can_manage=1)""",
        (member["tenant"], member["user_id"], row["kb_id"]),
    )
    if not grant or effective(s, row)[0] != row["policy_token"]:
        raise Problem(404, "citation_not_found")
    return hit(row, when)


def ready_pointer(s, version):
    pointer = s.one(
        """SELECT i.*,h.review_suspended,h.deleted FROM review_index_heads i
        JOIN doc_heads h USING(tenant,kb_id,document_id)
        WHERE i.tenant=? AND i.kb_id=? AND i.document_id=? AND i.revision=?""",
        tuple(version[k] for k in ("tenant", "kb_id", "document_id", "revision")),
    )
    if (
        not pointer
        or pointer["deleted"]
        or pointer["review_suspended"]
        or effective(s, version)[0] != pointer["policy_token"]
    ):
        raise Problem(404, "version_not_approved")
    return pointer


def pin_publication(s, version, site, pointer):
    s.execute(
        """INSERT INTO review_publications VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(tenant,slug,document_id,revision) DO UPDATE SET
        content_revision=excluded.content_revision,policy_token=excluded.policy_token""",
        (
            *tuple(version[k] for k in ("tenant", "kb_id", "document_id", "revision")),
            site,
            pointer["content_revision"],
            pointer["policy_token"],
        ),
    )


def enabled_for_site(db, site):
    with db.session() as s:
        if not installed(s):
            return False
        if s.pg:
            s.execute("SELECT set_config('docs.site',?,true)", (site,))
        row = s.one("SELECT tenant FROM sites WHERE slug=? AND enabled=1", (site,))
        return bool(row and enabled(s, row["tenant"]))


def public_rows(s, site, when):
    if s.pg:
        s.execute("SELECT set_config('docs.site',?,true)", (site,))
    st = s.one("SELECT tenant FROM sites WHERE slug=? AND enabled=1", (site,))
    if not st:
        raise Problem(404, "site_not_found")
    rows = s.all(
        """SELECT c.*,v.kind,p.display_title FROM review_chunks c"""
        + JOIN_HEAD
        + JOIN_VERSION
        + """
        JOIN publications p ON (p.tenant,p.kb_id,p.document_id,p.revision)=(v.tenant,v.kb_id,v.document_id,v.revision)
        JOIN review_publications rp ON
          (rp.tenant,rp.kb_id,rp.document_id,rp.revision,rp.slug,rp.content_revision,rp.policy_token)=
          (p.tenant,p.kb_id,p.document_id,p.revision,p.slug,i.content_revision,i.policy_token)
        WHERE p.tenant=? AND p.slug=? AND p.revoked_at IS NULL"""
        + DATE_FILTER,
        (st["tenant"], site, when, when),
    )
    tokens = {}
    visible = []
    for row in rows:
        key = row["tenant"], row["kb_id"], row["document_id"], row["kind"]
        if key not in tokens:
            tokens[key] = effective(s, row)[0]
        if tokens[key] == row["policy_token"]:
            visible.append(row)
    return st["tenant"], visible


def public_chat(db, site, question, *, before_commit=None, runtimes=None):
    when = today()
    with db.session() as s:
        tenant, rows = public_rows(s, site, when)
    from app.review.query_runtime import query_vectors

    vectors = query_vectors(question, rows, "hybrid", (runtimes or {}).get(tenant))
    picked = _score_chunks(question, rows, "hybrid", 3, query_vectors=vectors)
    if before_commit:
        before_commit()
    with db.session(write=True) as s:
        _, fresh = public_rows(s, site, when)
        allowed = {r["chunk_id"]: r for r in fresh}
        if any(r["chunk_id"] not in allowed for r in picked):
            picked = []
        else:
            picked = [allowed[r["chunk_id"]] for r in picked]
        from app.core.text import normalize
        from app.review.query_runtime import public_context_rows, public_source

        picked = [
            dict(
                row,
                body=public_source(row)["quote"],
                terms=normalize(row["terms"] + " " + public_source(row)["quote"]),
            )
            for row in public_context_rows(picked)
        ]
        picked = [row for row in picked if row["body"].strip()]
        status, answer, cited = _extract_public_answer(question, picked)
        default = s.one(
            "SELECT kb_id FROM site_kbs WHERE tenant=? AND slug=? ORDER BY kb_id LIMIT 1",
            (tenant, site),
        )
        record_event(
            s,
            tenant=tenant,
            kb_id=(
                cited[0]["kb_id"]
                if cited
                else default["kb_id"] if default else "unknown"
            ),
            channel="public",
            status=status,
        )
        citations = []
        for row in cited:
            ref = "p_" + secrets.token_urlsafe(12)
            s.execute(
                "INSERT INTO review_citations VALUES (?,?,?,?,?,?,?,?)",
                (
                    row["tenant"],
                    row["kb_id"],
                    row["document_id"],
                    row["revision"],
                    ref,
                    site,
                    row["chunk_id"],
                    int(time.time()) + CITATION_TTL,
                ),
            )
            citations.append(
                {
                    "ref": ref,
                    "title": row["display_title"],
                    **public_source(row),
                }
            )
        return {
            "status": status,
            "answer": answer,
            "citations": citations,
            "follow_up": None,
        }


def public_citation(db, site, ref):
    with db.session() as s:
        _, rows = public_rows(s, site, today())
        citation = s.one(
            "SELECT chunk_id FROM review_citations WHERE slug=? AND ref=? AND expires>?",
            (site, ref, int(time.time())),
        )
        row = next(
            (r for r in rows if citation and r["chunk_id"] == citation["chunk_id"]),
            None,
        )
        if not row:
            raise Problem(404, "citation_not_found")
        from app.review.query_runtime import public_source

        return {
            "ref": ref,
            "title": row["display_title"],
            **public_source(row),
        }
