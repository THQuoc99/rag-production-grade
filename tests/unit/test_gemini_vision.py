import json
import unittest

import httpx
from pydantic import SecretStr

from app.core.errors import Problem
from app.providers.gemini_vision import GeminiVision

IMAGE = b"\x89PNG\r\n\x1a\nsynthetic transport fixture only"
RESULT = {
    "description": "A blue box.",
    "observations": ["Blue surface"],
    "uncertainties": [],
}


def envelope(value=RESULT, finish="STOP"):
    return {
        "candidates": [
            {
                "finishReason": finish,
                "content": {"parts": [{"text": json.dumps(value)}]},
            }
        ]
    }


class GeminiVisionTests(unittest.TestCase):
    def test_expired_key_fails_over_and_reuses_successful_key(self):
        calls = []

        def handler(request):
            key = request.headers["x-goog-api-key"]
            calls.append(key)
            if key == "expired":
                return httpx.Response(
                    400, json={"error": {"details": [{"reason": "API_KEY_INVALID"}]}}
                )
            return httpx.Response(200, json=envelope())

        provider = GeminiVision(
            "gemini-test",
            SecretStr(""),
            keys=SecretStr("expired,working"),
            transport=httpx.MockTransport(handler),
        )
        provider.describe(IMAGE, "image/png", allow_external=True)
        provider.describe(IMAGE, "image/png", allow_external=True)
        self.assertEqual(calls, ["expired", "working", "working"])

    def test_rotation_is_bounded_and_does_not_retry_quota_or_other_errors(self):
        for status, payload, expected in (
            (401, {}, 2),
            (403, {"error": {"status": "PERMISSION_DENIED"}}, 1),
            (400, {"error": {"status": "INVALID_ARGUMENT"}}, 1),
            (429, {}, 1),
            (500, {}, 1),
        ):
            calls = []

            def handler(request, calls=calls, status=status, payload=payload):
                calls.append(request)
                return httpx.Response(status, json=payload)

            provider = GeminiVision(
                "gemini-test",
                SecretStr(""),
                keys=SecretStr("first,first,second"),
                transport=httpx.MockTransport(handler),
            )
            with self.subTest(status=status), self.assertRaises(Problem):
                provider.describe(IMAGE, "image/png", allow_external=True)
            self.assertEqual(len(calls), expected)

    def test_key_list_configuration_rejects_invalid_without_exposing_values(self):
        for value in ('["secret", 1]', "a,,b", ",".join(str(i) for i in range(17))):
            with self.subTest(case=len(value)), self.assertRaises(Problem) as caught:
                GeminiVision("gemini-test", SecretStr(""), keys=SecretStr(value))
            self.assertNotIn("secret", str(caught.exception))

    def test_json_list_overrides_single_key_and_stops_on_transport_or_output_error(
        self,
    ):
        for failure in ("network", "output"):
            calls = []

            def handler(request, calls=calls, failure=failure):
                calls.append(request.headers["x-goog-api-key"])
                if failure == "network":
                    raise httpx.ReadTimeout(
                        "private credentials must not escape", request=request
                    )
                return httpx.Response(200, json=envelope({"bad": "schema"}))

            provider = GeminiVision(
                "gemini-test",
                SecretStr("legacy"),
                keys=SecretStr('["primary", "backup"]'),
                transport=httpx.MockTransport(handler),
            )
            with self.subTest(failure=failure), self.assertRaises(Problem):
                provider.describe(IMAGE, "image/png", allow_external=True)
            self.assertEqual(calls, ["primary"])

    def test_all_keys_expired_returns_sanitized_error(self):
        provider = GeminiVision(
            "gemini-test",
            SecretStr(""),
            keys=SecretStr("one,two"),
            transport=httpx.MockTransport(lambda _: httpx.Response(401)),
        )
        with self.assertRaises(Problem) as caught:
            provider.describe(IMAGE, "image/png", allow_external=True)
        self.assertEqual(caught.exception.code, "gemini_keys_exhausted")

    def provider(self, handler):
        return GeminiVision(
            "gemini-test",
            SecretStr("private-test-key"),
            transport=httpx.MockTransport(handler),
        )

    def test_request_and_unverified_source_bound_draft(self):
        def handler(request):
            self.assertEqual(request.url.host, "generativelanguage.googleapis.com")
            self.assertEqual(request.url.query, b"")
            self.assertEqual(request.headers["x-goog-api-key"], "private-test-key")
            body = json.loads(request.content)
            self.assertIn("inlineData", body["contents"][0]["parts"][1])
            self.assertNotIn("tools", body)
            self.assertNotIn(
                "verified", body["generationConfig"]["responseJsonSchema"]["properties"]
            )
            return httpx.Response(200, json=envelope())

        draft = self.provider(handler).describe(IMAGE, "image/png", allow_external=True)
        self.assertEqual(draft.provider, "gemini")
        self.assertEqual(draft.model, "gemini-test")
        self.assertEqual(draft.review_status, "needs_review")
        self.assertFalse(draft.verified)
        self.assertEqual(draft.source_sha256, draft.image_sha256)

    def test_denied_external_and_bad_input_never_call_network(self):
        def unexpected(request):
            self.fail("network should not be called")

        for image, mime, allowed in (
            (IMAGE, "image/png", False),
            (b"bad", "image/png", True),
            (b"x" * (6 * 1024**2 + 1), "image/png", True),
        ):
            with self.subTest(mime=mime, allowed=allowed), self.assertRaises(Problem):
                self.provider(unexpected).describe(image, mime, allow_external=allowed)

    def test_partial_blocked_or_invalid_output_is_not_a_draft(self):
        for payload in (
            envelope(finish="MAX_TOKENS"),
            {"promptFeedback": {"blockReason": "SAFETY"}},
            envelope(RESULT | {"verified": True}),
            {"candidates": []},
        ):
            with self.subTest(payload=payload), self.assertRaises(Problem):
                self.provider(
                    lambda _, payload=payload: httpx.Response(200, json=payload)
                ).describe(IMAGE, "image/png", allow_external=True)

    def test_errors_are_sanitized_and_never_retried(self):
        for code in (302, 401, 429, 500):
            calls = []

            def handler(request, calls=calls, code=code):
                calls.append(request)
                return httpx.Response(
                    code,
                    text="private-test-key secret details",
                    headers={"Location": "https://other.example/"},
                )

            with self.subTest(code=code), self.assertRaises(Problem) as caught:
                self.provider(handler).describe(IMAGE, "image/png", allow_external=True)
            self.assertEqual(len(calls), 1)
            self.assertNotIn("private-test-key", str(caught.exception))

    def test_output_limit(self):
        with self.assertRaises(Problem) as caught:
            self.provider(
                lambda _: httpx.Response(200, content=b"x" * (1024**2 + 1))
            ).describe(IMAGE, "image/png", allow_external=True)
        self.assertEqual(caught.exception.code, "gemini_output_limit")

    def test_configuration(self):
        for model, key in (("../other", "key"), ("", "key"), ("gemini-test", "")):
            with self.subTest(model=model), self.assertRaises(Problem):
                GeminiVision(model, SecretStr(key))
