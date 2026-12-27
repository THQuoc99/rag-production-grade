from fastapi.responses import JSONResponse
import re


class LimitBody:
    """Cap both declared and chunked request bodies before JSON/multipart decoding."""

    def __init__(self, app, limit=7 * 1024**2, upload_limit=None, review_limit=None):
        self.upload_limit = upload_limit
        self.review_limit = review_limit
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"PUT", "POST", "PATCH"}:
            return await self.app(scope, receive, send)
        too_large = JSONResponse({"error": "payload_too_large"}, status_code=413)
        value = dict(scope["headers"]).get(b"content-length", b"0")
        limit = self.limit
        if (
            self.upload_limit
            and scope["method"] == "POST"
            and scope["path"].endswith(("/documents", "/versions"))
        ):
            limit = self.upload_limit
        if (
            self.review_limit
            and scope["method"] in {"PATCH", "POST"}
            and re.fullmatch(
                r"/v1/documents/[^/]+/versions/[1-9][0-9]*/review(?:/(?:resolve|approve|reject|suspend|retry))?",
                scope["path"],
            )
        ):
            limit = self.review_limit
        if not value.isdigit() or len(value) > 12 or int(value) > limit:
            return await too_large(scope, receive, send)
        data = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            data.extend(event.get("body", b""))
            if len(data) > limit:
                return await too_large(scope, receive, send)
            if not event.get("more_body"):
                break

        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        await self.app(scope, replay, send)
