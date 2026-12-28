"""Model-counted chunks from an approved canonical projection; never parses source files."""

import ast
import hashlib
import json
import re
from dataclasses import asdict, dataclass

from app.core.errors import Problem
from app.ingest.chunk_contract import ApprovedChunk


def identity(value):
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def code_ends(text):
    """Bounded Python AST boundaries; unknown/large/invalid languages keep line boundaries."""
    lines = text.splitlines(keepends=True)
    if not lines:
        return set()
    header = re.match(
        r"^\s*(`{3,}|~{3,})\s*(python|py)\s*$", lines[0].strip(), re.IGNORECASE
    )
    if not header or len(text.encode()) > 65536:
        return set()
    body = (
        "".join(lines[1:-1])
        if lines[-1].strip().startswith(header[1])
        else "".join(lines[1:])
    )
    try:
        tree = ast.parse(body)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        return {
            offsets[node.end_lineno + 1]
            for node in ast.walk(tree)
            if isinstance(node, ast.stmt)
            and node.end_lineno is not None
            and node.end_lineno + 1 < len(offsets)
        }
    except (SyntaxError, RecursionError, ValueError):
        return set()


@dataclass(frozen=True)
class ChunkPolicy:
    target_tokens: int = 384
    max_tokens: int = 512
    parent_tokens: int = 2048
    overlap_tokens: int = 48
    atomic_tokens: int = 2048

    def validate(self, runtime):
        values = asdict(self)
        if (
            any(type(v) is not int for v in values.values())
            or not 16
            <= self.target_tokens
            <= self.max_tokens
            <= self.parent_tokens
            <= runtime.max_tokens
            or not 0 <= self.overlap_tokens < self.target_tokens
            or not self.max_tokens <= self.atomic_tokens <= runtime.max_tokens
        ):
            raise Problem(503, "invalid_chunk_policy")

    def profile(self, runtime):
        self.validate(runtime)
        return "approved-token-v1-" + identity([asdict(self), runtime.profile])[:24]


def build_plan(document, scope, runtime, policy=None):
    """Caller must verify approval/revision/policy before invoking this function."""
    policy = policy or ChunkPolicy()
    policy.validate(runtime)
    profile = policy.profile(runtime)
    pieces = []
    blocks = {block.block_id: block for block in document.blocks}

    def formatted(path, text):
        return runtime.document_input(document.title, path, text)

    def count(path, text):
        return runtime.count(formatted(path, text))

    def append(block, start, end, strategy):
        if not block.text[start:end].strip():
            raise Problem(422, "blank_approved_chunk")
        pieces.append(
            {"block": block, "start": start, "end": end, "strategy": strategy}
        )
        if len(pieces) > 3000:
            raise Problem(422, "invalid_chunk_count")

    for block in document.blocks:
        text, path = block.text, block.heading_path
        if not text.strip():
            raise Problem(422, "blank_approved_chunk")
        kind = block.block_type
        syntax_ends = code_ends(text) if kind == "code" else set()
        tokens = count(path, text)
        if tokens <= policy.max_tokens:
            append(block, 0, len(text), "whole-block")
            continue
        if kind in {"math", "table_row"}:
            # Never cut a formula or row through a cell. Adaptive allowance is explicit.
            if tokens > policy.atomic_tokens:
                append(block, 0, len(text), "atomic-reference")
                continue
            append(block, 0, len(text), "atomic-adaptive")
            continue
        if count(path, "x") > policy.max_tokens:
            raise Problem(422, "chunk_context_token_limit")
        start = 0
        while start < len(text):
            low, high, end = start + 1, len(text), start
            # BPE counts need not be monotone; every selected candidate is checked exactly.
            while low <= high:
                middle = (low + high) // 2
                if count(path, text[start:middle]) <= policy.target_tokens:
                    end = middle
                    low = middle + 1
                else:
                    high = middle - 1
            if end == start:
                raise Problem(422, "chunk_token_limit")
            if end < len(text):
                candidates = [
                    m.end()
                    for m in re.finditer(r"\n\n|\n|[.!?]\s+|\s+", text[start:end])
                ]
                # Code/list boundaries stay at full lines, never inside an identifier.
                if kind in {"code", "list"}:
                    candidates = [m.end() for m in re.finditer(r"\n", text[start:end])]
                    statement_ends = sorted(
                        point - start for point in syntax_ends if start < point <= end
                    )
                    if statement_ends:
                        candidates = statement_ends
                    if not candidates:
                        line_end = text.find("\n", start)
                        line_end = len(text) if line_end < 0 else line_end + 1
                        if count(path, text[start:line_end]) > policy.atomic_tokens:
                            pieces[:] = [
                                piece
                                for piece in pieces
                                if piece["block"].block_id != block.block_id
                            ]
                            append(block, 0, len(text), "atomic-reference")
                            break
                        end = line_end
                if candidates:
                    candidate = start + candidates[-1]
                    if (
                        candidate > start
                        and count(path, text[start:candidate]) <= policy.max_tokens
                    ):
                        end = candidate
            if count(path, text[start:end]) > (
                policy.atomic_tokens if kind in {"code", "list"} else policy.max_tokens
            ):
                raise Problem(422, "chunk_token_limit")
            append(
                block,
                start,
                end,
                (
                    "python-statement"
                    if end in syntax_ends
                    else "line-aware" if kind in {"code", "list"} else "recursive-token"
                ),
            )
            if end == len(text):
                break
            previous = start
            start = end
            if policy.overlap_tokens and kind not in {"code", "list"}:
                # Token-counted overlap, with guaranteed progress and complete source coverage.
                low, high, best = previous + 1, end - 1, end
                while low <= high:
                    middle = (low + high) // 2
                    if runtime.count(text[middle:end]) <= policy.overlap_tokens:
                        best, high = middle, middle - 1
                    else:
                        low = middle + 1
                start = max(previous + 1, best)

    def key(piece):
        block = piece["block"]
        loc = block.source_refs[0].location
        # Keep tables, provenance and section boundaries intact; page transitions may merge.
        return (
            tuple(block.heading_path),
            loc.section,
            loc.part,
            loc.role,
            block.provenance.method,
            "table" if block.block_type == "table_row" else block.block_type,
            loc.table if block.block_type == "table_row" else None,
        )

    groups = []
    for piece in pieces:
        group = groups[-1] if groups else None
        can_merge = bool(
            group
            and key(group[-1]) == key(piece)
            and piece["block"].block_type not in {"code", "math", "image", "list"}
            and group[-1]["block"].block_id != piece["block"].block_id
            and piece["strategy"] != "atomic-reference"
            and all(member["strategy"] != "atomic-reference" for member in group)
        )
        if can_merge:
            joined = "\n\n".join(
                p["block"].text[p["start"] : p["end"]] for p in [*group, piece]
            )
            if count(piece["block"].heading_path, joined) <= policy.max_tokens:
                group.append(piece)
                continue
        groups.append([piece])

    sources, parts = [], []
    for group in groups:
        first = group[0]["block"]
        content = "\n\n".join(p["block"].text[p["start"] : p["end"]] for p in group)
        refs = [
            {
                "block_id": p["block"].block_id,
                "start": p["start"],
                "end": p["end"],
                "source_ref": p["block"].source_refs[0].model_dump(exclude_none=True),
            }
            for p in group
        ]
        source_id = "rs_" + identity([scope, profile, refs])[:32]
        location = first.source_refs[0].location.model_dump(exclude_none=True)
        location.update(approved_source_refs=refs)
        if location["kind"] == "line":
            location["line_start"] += first.text[: group[0]["start"]].count("\n")
            location["line_end"] = location["line_start"] + content.count("\n")
        source = {
            "source_id": source_id,
            "original_block_id": first.block_id,
            "original_block_ids": list(
                dict.fromkeys(p["block"].block_id for p in group)
            ),
            "kind": first.block_type,
            "path": first.heading_path,
            "text": content,
            "locator": dict(location),
        }
        sources.append(source)
        input_text = formatted(first.heading_path, content)
        deferred = group[0]["strategy"] == "atomic-reference"
        if deferred:
            # Embed only approved title/heading/structural metadata; retain full content separately.
            metadata = (
                first.block_type
                + " "
                + " ".join(first.source_refs[0].location.columns or [])
            )
            input_text = formatted(first.heading_path, metadata)
        amount = runtime.count(input_text)
        if amount > policy.max_tokens and (
            len(group) != 1 or amount > policy.atomic_tokens
        ):
            raise Problem(422, "chunk_token_limit")
        locator = dict(
            location,
            source_id=source_id,
            section_path=first.heading_path,
            start=0,
            end=len(content),
            block_kind=first.block_type,
            token_count=amount,
            content_hash=hashlib.sha256(content.encode()).hexdigest(),
            strategy_version=profile,
            strategy=(
                group[0]["strategy"]
                if len(group) == 1
                else "row-group" if first.block_type == "table_row" else "merge-small"
            ),
            embedding_model=runtime.model,
            embedding_dimensions=runtime.dimensions,
        )
        if deferred:
            locator["full_block_reference"] = {
                "source_id": source_id,
                "original_block_id": first.block_id,
                "content_hash": hashlib.sha256(content.encode()).hexdigest(),
                "token_count": count(first.heading_path, content),
            }
        parts.append(
            {
                "chunk_id": "ch_" + identity([scope, profile, refs, content])[:32],
                "source_id": source_id,
                "start": 0,
                "end": len(content),
                "text": content,
                "locator": locator,
                "input": input_text,
                "sparse_text": input_text + "\n" + content if deferred else input_text,
                "input_sha": hashlib.sha256(input_text.encode()).hexdigest(),
            }
        )
    if not parts:
        raise Problem(422, "invalid_chunk_count")

    def parent_content(indexes):
        refs = []
        for index in indexes:
            for ref in parts[index]["locator"]["approved_source_refs"]:
                if (
                    refs
                    and refs[-1]["block_id"] == ref["block_id"]
                    and refs[-1]["end"] >= ref["start"]
                ):
                    refs[-1] = dict(refs[-1], end=max(refs[-1]["end"], ref["end"]))
                else:
                    refs.append(dict(ref))
        return (
            "\n\n".join(
                blocks[ref["block_id"]].text[ref["start"] : ref["end"]] for ref in refs
            ),
            refs,
        )

    # Parent context is stored with its approved source mappings, never separately embedded.
    parent_groups = []
    for index, part in enumerate(parts):
        current = parent_groups[-1] if parent_groups else None
        if current:
            before = parts[current[-1]]
            same_section = all(
                before["locator"].get(field) == part["locator"].get(field)
                for field in ("section_path", "section", "part", "role")
            )
            same_section = (
                same_section
                and not part["locator"].get("full_block_reference")
                and not before["locator"].get("full_block_reference")
            )
            joined, _ = parent_content([*current, index])
            if (
                same_section
                and count(part["locator"]["section_path"], joined)
                <= policy.parent_tokens
            ):
                current.append(index)
                continue
        parent_groups.append([index])
    for indexes in parent_groups:
        parent_text, parent_refs = parent_content(indexes)
        parent_id = "pa_" + identity([scope, profile, parent_refs])[:32]
        parent = {
            "parent_chunk_id": parent_id,
            "text": parent_text,
            "source_refs": parent_refs,
            "token_count": count(
                parts[indexes[0]]["locator"]["section_path"], parent_text
            ),
        }
        deferred = any(
            parts[index]["locator"].get("full_block_reference") for index in indexes
        )
        if deferred:
            parent["deferred_expansion"] = True
        if not deferred and parent["token_count"] > max(
            policy.parent_tokens, policy.atomic_tokens
        ):
            raise Problem(422, "parent_token_limit")
        for index in indexes:
            parts[index]["parent_id"] = parent_id
            parts[index]["locator"]["parent"] = parent
    parts = [
        ApprovedChunk.model_validate(part).model_dump(mode="json", exclude_none=True)
        for part in parts
    ]
    return sources, parts, profile
