"""Scoped search, publication management, and grounded public chat for Documents 2.0."""

import json
import secrets
import time
from datetime import date

from app.core.errors import Problem
from app.core.text import normalize, terms
from app.db.database import Database, Session, dot, encode_vector
from app.ingest.txt import manage, today
from app.observability.runtime import request_id
from app.providers.embeddings import FeatureHash

CITATION_TTL = 3600


def _locator(row, s=None) -> dict:
    if s is not None:
        from app.db.document_formats import evidence

        locator = evidence(s, row["chunk_id"])
        if locator is not None:
            return locator
    return {
        "kind": "line",
        "line_start": 1,
        "line_end": 1,
        "start": row["start_pos"],
        "end": row["end_pos"],
    }


def locator_label(locator):
    path = " > ".join(locator.get("section_path", []))
    role = {
        "header": "Đầu trang",
        "footer": "Chân trang",
        "footnote": "Chú thích",
        "endnote": "Chú thích cuối",
    }.get(locator.get("role"), "")
    if role:
        prefix = role + (
            " " + str(locator["note_id"]) if locator.get("note_id") else ""
        )
        path = prefix + (" > " + path if path else "")
    if locator["kind"] == "page":
        return "Trang " + str(locator["page"])
    if locator["kind"] == "table":
        return (
            (("Trang " + str(locator["page"]) + " · ") if "page" in locator else "")
            + (path + " · " if path else "")
            + "Bảng "
            + str(locator["table"])
            + ", hàng "
            + str(locator["row"])
        )
    if locator["kind"] == "paragraph":
        return (path + " · " if path else "") + "Đoạn " + str(locator["paragraph"])
    start = locator.get("line_start", 1)
    end = locator.get("line_end", start)
    return (
        (path + " · " if path else "")
        + "Dòng "
        + str(start)
        + (("-" + str(end)) if end != start else "")
    )


def _cosine(a: list[float], raw) -> float:
    if isinstance(raw, (bytes, bytearray)):
        return dot(encode_vector(a, False), bytes(raw))
    vec = json.loads(raw) if isinstance(raw, str) else list(raw)
    return sum(x * y for x, y in zip(a, vec))


def _score_chunks(
    question: str, rows: list[dict], mode: str, top_k: int, *, query_vectors=None
) -> list[dict]:
    q_terms = terms(question)
    q_norm = normalize(question).split()
    q_vec = FeatureHash(384).embed([question])[0] if mode != "lexical" else []
    scored = []
    for row in rows:
        chunk_terms = set((row["terms"] or "").split())
        lex_hits = sum(1 for t in q_terms if t in chunk_terms)
        lex_score = lex_hits / max(len(q_terms), 1)
        if not lex_hits and q_norm:
            body_norm = set(normalize(row["body"]).split())
            lex_score = sum(1 for t in q_norm if t in body_norm) / max(len(q_norm), 1)
        dense_score = 0.0
        if mode != "lexical" and row["embedding"] is not None:
            # sqlite3.Row membership tests values; keys() also supports PostgreSQL rows.
            profile = row["profile"] if "profile" in row.keys() else ""  # noqa: SIM118
            selected_vector = q_vec
            if "/approved-v2/" in profile:
                if not query_vectors or profile not in query_vectors:
                    raise Problem(503, "embedding_profile_unavailable")
                selected_vector = query_vectors[profile]
                from app.review.index_validation import vector_values

                if len(vector_values(row["embedding"])) != len(selected_vector):
                    raise Problem(503, "embedding_profile_mismatch")
            dense_score = max(0.0, _cosine(selected_vector, row["embedding"]))
        if mode == "lexical":
            score = lex_score
        elif mode == "dense":
            score = dense_score
        else:
            score = 0.65 * lex_score + 0.35 * dense_score
        if (
            (mode == "lexical" and lex_score > 0)
            or (mode == "dense" and dense_score >= 0.22)
            or (mode == "hybrid" and (lex_score > 0 or dense_score >= 0.22))
        ):
            scored.append((score, row))
    scored.sort(
        key=lambda item: (-item[0], item[1]["document_id"], item[1]["position"])
    )
    return [row for _, row in scored[:top_k]]


def _internal_visible_versions(
    s: Session, member, *, kb_ids, domain_ids, target_date: str
):
    grant_rows = s.all(
        """SELECT kb_id, can_read, can_manage, can_history
           FROM kb_grants WHERE tenant=? AND user_id=?""",
        (member["tenant"], member["user_id"]),
    )
    grants = {r["kb_id"]: r for r in grant_rows}
    if kb_ids:
        for kb in kb_ids:
            g = grants.get(kb)
            if not g or not (g["can_read"] or g["can_manage"]):
                raise Problem(403, "kb_forbidden")
        allowed_kbs = list(kb_ids)
    else:
        allowed_kbs = [
            kb for kb, g in grants.items() if g["can_read"] or g["can_manage"]
        ]
    if not allowed_kbs:
        return []
    placeholders = ",".join("?" for _ in allowed_kbs)
    from app.db.review import enabled as review_enabled

    strict = review_enabled(s, member["tenant"])
    sql = f"""
        SELECT v.tenant, v.kb_id, v.document_id, v.revision, v.domain_id, v.title, v.groups_json, v.kind
        FROM doc_versions v
        JOIN doc_heads h USING(tenant, kb_id, document_id)
        WHERE v.tenant=? AND h.deleted=0 AND v.object_key IS NOT NULL
          AND v.kb_id IN ({placeholders})
          AND v.valid_from <= ? AND (v.valid_to IS NULL OR ? < v.valid_to)
    """
    if strict:
        sql = sql.replace(
            "v.groups_json, v.kind",
            "v.groups_json, v.kind, i.content_revision, i.policy_token, i.profile AS index_profile",
        )
        sql = sql.replace(
            "JOIN doc_heads h",
            "JOIN review_index_heads i USING(tenant,kb_id,document_id,revision) JOIN doc_heads h",
        )
        sql += " AND h.review_suspended=0"
    params: list = [member["tenant"], *allowed_kbs, target_date, target_date]
    if domain_ids:
        d_ph = ",".join("?" for _ in domain_ids)
        sql += f" AND v.domain_id IN ({d_ph})"
        params.extend(domain_ids)
    rows = s.all(sql + " ORDER BY v.document_id, v.revision DESC", tuple(params))

    latest: dict[tuple[str, str], dict] = {}
    for row in rows:
        if strict:
            from app.review.policies import effective

            if effective(s, row)[0] != row["policy_token"]:
                continue
        key = (row["kb_id"], row["document_id"])
        if key in latest:
            continue
        latest[key] = row
    return list(latest.values())


def record_event(
    s: Session,
    *,
    tenant: str,
    kb_id: str,
    channel: str,
    status: str,
    http_status: int = 200,
) -> None:
    req_id = request_id.get() or secrets.token_hex(12)
    s.execute(
        """INSERT INTO query_events(request_id,tenant,kb_id,channel,status,http_status,created_day,created_at)
           VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""",
        (req_id, tenant, kb_id, channel, status, http_status, today(), time.time()),
    )


def internal_search(s: Session, member, body: dict) -> dict:
    from app.db.review import enabled

    if enabled(s, member["tenant"]):
        from app.review.search import internal_search as approved_search

        return approved_search(s, member, body)
    target_date = (body["as_of"] or date.fromisoformat(today())).isoformat()
    versions = _internal_visible_versions(
        s,
        member,
        kb_ids=body.get("kb_ids"),
        domain_ids=body.get("domain_ids"),
        target_date=target_date,
    )
    if not versions:
        return {"executed_mode": body["mode"], "degraded_reason": None, "hits": []}
    chunks = []
    for v in versions:
        rows = s.all(
            """SELECT c.tenant, c.kb_id, c.document_id, c.revision, c.position,
                      c.chunk_id, c.start_pos, c.end_pos, c.body, c.terms, c.embedding
               FROM doc_chunks c
               WHERE c.tenant=? AND c.kb_id=? AND c.document_id=? AND c.revision=?""",
            (v["tenant"], v["kb_id"], v["document_id"], v["revision"]),
        )
        chunks.extend(rows)
    picked = _score_chunks(body["question"], chunks, body["mode"], body["top_k"])
    return {
        "executed_mode": body["mode"],
        "degraded_reason": None,
        "hits": [
            {
                "document_id": r["document_id"],
                "revision": r["revision"],
                "chunk_id": r["chunk_id"],
                "locator": dict(_locator(r, s), as_of=target_date),
                "text": r["body"],
            }
            for r in picked
        ],
    }


def internal_citation(s: Session, member, chunk_id: str, as_of=None) -> dict:
    from app.db.review import enabled

    if enabled(s, member["tenant"]):
        from app.review.search import internal_citation as approved_citation

        return approved_citation(s, member, chunk_id, as_of)
    row = s.one(
        """SELECT c.*, v.groups_json, v.valid_from, v.valid_to, v.object_key, h.deleted
           FROM doc_chunks c
           JOIN doc_versions v USING(tenant, kb_id, document_id, revision)
           JOIN doc_heads h USING(tenant, kb_id, document_id)
           WHERE c.tenant=? AND c.chunk_id=?""",
        (member["tenant"], chunk_id),
    )
    now = as_of.isoformat() if as_of else today()
    if (
        not row
        or row["deleted"]
        or not row["object_key"]
        or not (
            row["valid_from"] <= now and (not row["valid_to"] or now < row["valid_to"])
        )
    ):
        raise Problem(404, "citation_not_found")
    grant = s.one(
        "SELECT can_read FROM kb_grants WHERE tenant=? AND user_id=? AND kb_id=?",
        (member["tenant"], member["user_id"], row["kb_id"]),
    )
    if not grant:
        raise Problem(404, "citation_not_found")
    return {
        "document_id": row["document_id"],
        "revision": row["revision"],
        "chunk_id": row["chunk_id"],
        "locator": dict(_locator(row, s), as_of=now),
        "text": row["body"],
    }


def publish(
    s: Session,
    member,
    doc: str,
    rev: int,
    site: str,
    display_title: str,
    confirmed: bool,
) -> dict:
    if not confirmed:
        raise Problem(422, "confirmation_required")
    head = s.one(
        "SELECT * FROM doc_heads WHERE tenant=? AND document_id=? AND deleted=0",
        (member["tenant"], doc),
    )
    if not head:
        raise Problem(404, "document_not_found")
    manage(s, member, head["kb_id"])
    ver = s.one(
        """SELECT v.tenant, v.kb_id, v.document_id, v.revision, v.object_key, j.state
           FROM doc_versions v JOIN jobs j USING(tenant, kb_id, document_id, revision)
           WHERE v.tenant=? AND v.kb_id=? AND v.document_id=? AND v.revision=? AND j.operation='index'""",
        (member["tenant"], head["kb_id"], doc, rev),
    )
    from app.db.review import enabled as review_enabled

    strict = review_enabled(s, member["tenant"])
    if not ver or not ver["object_key"] or (ver["state"] != "ready" and not strict):
        raise Problem(404, "version_not_ready")
    if strict:
        from app.review.search import ready_pointer

        ver = s.one(
            "SELECT * FROM doc_versions WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
            (member["tenant"], head["kb_id"], doc, rev),
        )
        pointer = ready_pointer(s, ver)
    if s.pg:
        s.execute("SELECT set_config('docs.site',?,true)", (site,))
    site_row = s.one(
        """SELECT sk.tenant FROM site_kbs sk JOIN sites st USING(tenant, slug)
           WHERE sk.tenant=? AND sk.slug=? AND sk.kb_id=? AND st.enabled=1""",
        (member["tenant"], site, head["kb_id"]),
    )
    if not site_row:
        raise Problem(404, "site_not_found")
    now = time.time()
    s.execute(
        """INSERT INTO publications(tenant,slug,kb_id,document_id,revision,display_title,published_by,published_at,revoked_at)
           VALUES (?,?,?,?,?,?,?,?,NULL)
           ON CONFLICT (tenant,slug,document_id,revision)
           DO UPDATE SET display_title=excluded.display_title,
                         published_by=excluded.published_by,
                         published_at=excluded.published_at,
                         revoked_at=NULL""",
        (
            member["tenant"],
            site,
            head["kb_id"],
            doc,
            rev,
            display_title,
            member["user_id"],
            now,
        ),
    )
    if strict:
        from app.review.search import pin_publication

        pin_publication(s, ver, site, pointer)
    return {
        "document_id": doc,
        "revision": rev,
        "site": site,
        "display_title": display_title,
        "state": "published",
    }


def unpublish(s: Session, member, doc: str, rev: int, site: str) -> None:
    head = s.one(
        "SELECT * FROM doc_heads WHERE tenant=? AND document_id=? AND deleted=0",
        (member["tenant"], doc),
    )
    if not head:
        raise Problem(404, "document_not_found")
    manage(s, member, head["kb_id"])
    changed = s.execute(
        """UPDATE publications SET revoked_at=?
           WHERE tenant=? AND slug=? AND kb_id=? AND document_id=? AND revision=? AND revoked_at IS NULL""",
        (time.time(), member["tenant"], site, head["kb_id"], doc, rev),
    ).rowcount
    if not changed:
        raise Problem(404, "publication_not_found")


def _extract_public_answer(
    question: str, hits: list[dict]
) -> tuple[str, str, list[dict]]:
    if not hits:
        return (
            "insufficient_evidence",
            "Mình chưa có thông tin được công bố cho câu hỏi này.",
            [],
        )
    best = hits[0]
    quote = best["body"].strip()
    q_terms = set(terms(question))
    ev_terms = set((best["terms"] or "").split()) | set(normalize(quote).split())
    missing = [t for t in q_terms if t not in ev_terms]
    # Detect multi-part questions where key requested concepts (e.g. fee/cost) are absent.
    if missing and len(missing) >= max(2, len(q_terms) // 3):
        return (
            "partial",
            f"{quote} Mình chưa có thông tin về phần còn lại trong câu hỏi.",
            [best],
        )
    return ("answered", quote, [best])


def public_chat(
    db: Database, site_slug: str, question: str, *, before_commit=None, runtimes=None
) -> dict:
    from app.review.search import enabled_for_site

    if enabled_for_site(db, site_slug):
        from app.review.search import public_chat as approved_chat

        return approved_chat(
            db, site_slug, question, before_commit=before_commit, runtimes=runtimes
        )
    now_date = today()
    with db.session() as s:
        if s.pg:
            s.execute("SELECT set_config('docs.site',?,true)", (site_slug,))
        site = s.one(
            "SELECT tenant FROM sites WHERE slug=? AND enabled=1", (site_slug,)
        )
        if not site:
            raise Problem(404, "site_not_found")
        tenant = site["tenant"]
        site_kb_row = s.one(
            "SELECT kb_id FROM site_kbs WHERE tenant=? AND slug=? ORDER BY kb_id LIMIT 1",
            (tenant, site_slug),
        )
        default_kb = site_kb_row["kb_id"] if site_kb_row else "unknown"
        rows = s.all(
            """SELECT c.tenant, c.kb_id, c.document_id, c.revision, c.position,
                      c.chunk_id, c.start_pos, c.end_pos, c.body, c.terms, c.embedding,
                      p.display_title
               FROM publications p
               JOIN doc_versions v USING(tenant, kb_id, document_id, revision)
               JOIN doc_heads h USING(tenant, kb_id, document_id)
               JOIN doc_chunks c ON c.tenant=v.tenant AND c.kb_id=v.kb_id
                 AND c.document_id=v.document_id AND c.revision=v.revision
               WHERE p.tenant=? AND p.slug=? AND p.revoked_at IS NULL
                 AND h.deleted=0 AND v.object_key IS NOT NULL
                 AND v.valid_from <= ? AND (v.valid_to IS NULL OR ? < v.valid_to)""",
            (tenant, site_slug, now_date, now_date),
        )
    picked = _score_chunks(question, rows, "hybrid", 3)
    status, answer, cited = _extract_public_answer(question, picked)
    if before_commit is not None:
        before_commit()
    if not cited:
        with db.session(write=True) as s:
            if s.pg:
                s.execute("SELECT set_config('docs.site',?,true)", (site_slug,))
            record_event(
                s, tenant=tenant, kb_id=default_kb, channel="public", status=status
            )
        return {"status": status, "answer": answer, "citations": [], "follow_up": None}

    expires = int(time.time()) + CITATION_TTL
    citations = []
    with db.session(write=True) as s:
        if s.pg:
            s.execute("SELECT set_config('docs.site',?,true)", (site_slug,))
        for item in cited:
            still_ok = s.one(
                """SELECT 1 FROM publications p
                   JOIN sites st USING(tenant, slug)
                   JOIN doc_versions v USING(tenant, kb_id, document_id, revision)
                   JOIN doc_heads h USING(tenant, kb_id, document_id)
                   WHERE p.tenant=? AND p.slug=? AND p.document_id=? AND p.revision=?
                     AND p.revoked_at IS NULL AND st.enabled=1 AND h.deleted=0
                     AND v.object_key IS NOT NULL
                     AND v.valid_from <= ? AND (v.valid_to IS NULL OR ? < v.valid_to)""",
                (
                    tenant,
                    site_slug,
                    item["document_id"],
                    item["revision"],
                    now_date,
                    now_date,
                ),
            )
            if not still_ok:
                record_event(
                    s,
                    tenant=tenant,
                    kb_id=item["kb_id"],
                    channel="public",
                    status="insufficient_evidence",
                )
                return {
                    "status": "insufficient_evidence",
                    "answer": "Mình chưa có thông tin được công bố cho câu hỏi này.",
                    "citations": [],
                    "follow_up": None,
                }
        record_event(
            s,
            tenant=tenant,
            kb_id=cited[0]["kb_id"],
            channel="public",
            status=status,
        )
        for item in cited:
            ref = "p_" + secrets.token_urlsafe(12)
            s.execute(
                "INSERT INTO public_citations VALUES (?,?,?,?,?,?,?,?)",
                (
                    ref,
                    tenant,
                    site_slug,
                    item["kb_id"],
                    item["document_id"],
                    item["revision"],
                    item["chunk_id"],
                    expires,
                ),
            )
            citations.append(
                {
                    "ref": ref,
                    "title": item["display_title"],
                    "locator": locator_label(_locator(item, s)),
                    "quote": item["body"].strip(),
                }
            )
    return {
        "status": status,
        "answer": answer,
        "citations": citations,
        "follow_up": None,
    }


def public_citation(db: Database, site_slug: str, ref: str) -> dict:
    from app.review.search import enabled_for_site

    if enabled_for_site(db, site_slug):
        from app.review.search import public_citation as approved_citation

        return approved_citation(db, site_slug, ref)
    now_date = today()
    now_ts = int(time.time())
    with db.session() as s:
        if s.pg:
            s.execute("SELECT set_config('docs.site',?,true)", (site_slug,))
        row = s.one(
            """SELECT pc.ref, p.display_title, c.body, c.chunk_id, c.start_pos, c.end_pos
               FROM public_citations pc
               JOIN sites st USING(tenant, slug)
               JOIN publications p USING(tenant, slug, kb_id, document_id, revision)
               JOIN doc_versions v USING(tenant, kb_id, document_id, revision)
               JOIN doc_heads h USING(tenant, kb_id, document_id)
               JOIN doc_chunks c ON c.tenant=v.tenant AND c.kb_id=v.kb_id
                 AND c.document_id=v.document_id AND c.revision=v.revision
                 AND c.chunk_id=pc.chunk_id
               WHERE pc.ref=? AND pc.slug=? AND pc.expires>?
                 AND st.enabled=1 AND p.revoked_at IS NULL AND h.deleted=0
                 AND v.object_key IS NOT NULL
                 AND v.valid_from <= ? AND (v.valid_to IS NULL OR ? < v.valid_to)""",
            (ref, site_slug, now_ts, now_date, now_date),
        )
        label = locator_label(_locator(row, s)) if row else None
    if not row:
        raise Problem(404, "citation_not_found")
    return {
        "ref": row["ref"],
        "title": row["display_title"],
        "locator": label,
        "quote": row["body"].strip(),
    }
