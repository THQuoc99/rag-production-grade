"""Select only matching embedding spaces after permission-aware candidate collection."""

import json

from app.core.errors import Problem


def query_vectors(question, rows, mode, runtime):
    if mode == "lexical":
        return {}
    profiles = {row["profile"] for row in rows if "/approved-v2/" in row["profile"]}
    if not profiles:
        return {}
    candidates = (
        list(runtime.values())
        if isinstance(runtime, dict)
        else (
            list(runtime)
            if isinstance(runtime, (list, tuple))
            else [runtime] if runtime is not None else []
        )
    )
    result, reused = {}, {}
    for profile in sorted(profiles):
        matches = [item for item in candidates if profile.endswith("/" + item.profile)]
        if len(matches) != 1:
            raise Problem(503, "embedding_profile_unavailable")
        selected = matches[0]
        if selected.profile not in reused:
            with selected.operation():
                reused[selected.profile] = selected.embed_query(question)
        result[profile] = reused[selected.profile]
    return result


def context_hits(rows, when, token_budget=2048):
    from app.review.search import hit

    hits, seen = [], set()
    for row in rows:
        item = hit(row, when)
        if item["locator"].get("full_block_reference"):
            item["context_eligible"] = False
        parent = item["locator"].pop("parent", None)
        if (
            parent
            and parent["parent_chunk_id"] not in seen
            and parent["token_count"] <= token_budget
        ):
            seen.add(parent["parent_chunk_id"])
            token_budget -= parent["token_count"]
            item["parent_context"] = parent
            item["context_eligible"] = True
        hits.append(item)
    return hits


def public_source(row, token_budget=2048):
    from app.retrieval.knowledge_search import locator_label

    location = json.loads(row["locator_json"])
    parent = location.get("parent")
    if (
        location.get("full_block_reference")
        and parent
        and parent["token_count"] > token_budget
    ):
        return {
            "locator": locator_label(location),
            "quote": "",
            "context_available": False,
            "source_refs": parent["source_refs"],
        }
    if not parent or parent["token_count"] > token_budget:
        return {"locator": locator_label(location), "quote": row["body"].strip()}
    refs = parent["source_refs"]
    labels = list(
        dict.fromkeys(locator_label(ref["source_ref"]["location"]) for ref in refs)
    )
    label = " · ".join(labels[:16]) + (
        f" · +{len(labels)-16} vùng" if len(labels) > 16 else ""
    )
    return {
        "locator": label,
        "quote": parent["text"].strip(),
        "source_refs": refs,
        "context_level": "parent",
    }


def public_context_rows(rows, token_budget=2048):
    """Keep citation expansion reproducible while sharing the whole answer budget."""
    selected, seen = [], set()
    for row in rows:
        parent = json.loads(row["locator_json"]).get("parent")
        if parent:
            identity = parent["parent_chunk_id"]
            if identity in seen or parent["token_count"] > token_budget:
                continue
            seen.add(identity)
            token_budget -= parent["token_count"]
        selected.append(row)
    return selected
