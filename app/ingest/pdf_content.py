"""Inspect painted XObjects recursively without executing actions or opening URLs."""

from app.core.errors import Problem


def inspect_content(
    contents, resources, reader, depth=0, budget=None, text_risks=None, text_state=None
):
    from pypdf.generic import ContentStream

    if contents is None:
        return False, False
    if depth > 16:
        raise Problem(422, "unsupported_pdf_content")
    if budget is None:
        budget = [1_000_000]
    if hasattr(resources, "get_object"):
        resources = resources.get_object()
    if text_risks is not None and text_state is None:
        from app.ingest.pdf_text_trust import TextTrust

        text_state = TextTrust(text_risks)
    images = False
    painted = False
    paints = {
        b"Do",
        b"BI",
        b"INLINE IMAGE",
        b"S",
        b"s",
        b"f",
        b"F",
        b"f*",
        b"B",
        b"B*",
        b"b",
        b"b*",
        b"sh",
        b"Tj",
        b"TJ",
        b"'",
        b'"',
    }
    for args, op in ContentStream(contents, reader).operations:
        budget[0] -= 1
        if budget[0] < 0:
            raise Problem(413, "pdf_complexity_limit")
        painted = painted or op in paints
        if text_state is not None:
            text_state.step(op, args, resources)
        if op in {b"BI", b"INLINE IMAGE"}:
            images = True
        if op == b"Do":
            if "/XObject" not in resources or not args:
                raise Problem(422, "invalid_pdf")
            obj = resources["/XObject"][args[0]]
            if text_risks is not None and "/OC" in obj:
                text_risks.add("optional_content")
            if obj.get("/Subtype") == "/Image":
                images = True
                if text_state is not None and text_state.history[0]:
                    text_state.candidates["image"] += 1
            elif obj.get("/Subtype") == "/Form":
                # Dictionary indexing resolves indirect resource dictionaries.
                nested = resources
                if "/Resources" in obj:
                    nested = obj["/Resources"]
                found, paint = inspect_content(
                    obj,
                    nested,
                    reader,
                    depth + 1,
                    budget,
                    text_risks,
                    text_state.fork() if text_state is not None else None,
                )
                images = images or found
                painted = painted or paint
            else:
                raise Problem(422, "unsupported_pdf_content")
    return images, painted
