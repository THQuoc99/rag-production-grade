"""Explicit vision calls with bounded auth-key failover; no backend fallback."""

import base64
import hashlib
import json
import re

import httpx
from pydantic import SecretStr

from app.core.errors import Problem
from app.ingest.visual_description import (
    DESCRIPTION_PROMPT,
    ImageDescription,
    VisualDescriptionDraft,
)


class GeminiVision:
    def __init__(
        self,
        model: str,
        key: SecretStr,
        *,
        keys: SecretStr | None = None,
        transport=None,
    ):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model):
            raise Problem(503, "gemini_model_required")
        raw = keys.get_secret_value().strip() if keys else ""
        if not raw and not key.get_secret_value():
            raise Problem(503, "gemini_key_required")
        try:
            values = (
                (json.loads(raw) if raw.startswith("[") else raw.split(","))
                if raw
                else [key.get_secret_value()]
            )
            if not isinstance(values, list) or not 1 <= len(values) <= 16:
                raise ValueError
            if any(
                not isinstance(v, str)
                or not v
                or any(c.isspace() for c in v)
                or any(c in v for c in "\"'[],;")
                for v in values
            ):
                raise ValueError
        except (ValueError, TypeError):
            raise Problem(503, "gemini_keys_invalid") from None
        self._keys = tuple(SecretStr(v) for v in dict.fromkeys(values))
        self._active = 0
        self.model, self._transport = model, transport

    def _request(self, client, url, body):
        order = tuple(range(self._active, len(self._keys))) + tuple(range(self._active))
        for index in order:
            with client.stream(
                "POST",
                url,
                json=body,
                headers={"x-goog-api-key": self._keys[index].get_secret_value()},
            ) as response:
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 1024**2:
                        raise Problem(502, "gemini_output_limit")
                invalid_key = response.status_code == 401
                if response.status_code in (400, 403):
                    try:
                        details = json.loads(raw).get("error", {}).get("details", [])
                        invalid_key = any(
                            isinstance(item, dict)
                            and item.get("reason")
                            in {"API_KEY_INVALID", "API_KEY_EXPIRED"}
                            for item in details
                        )
                    except (ValueError, TypeError, AttributeError):
                        invalid_key = False
                if invalid_key:
                    continue
                if response.status_code == 429:
                    raise Problem(503, "gemini_rate_limited")
                if response.status_code != 200:
                    raise Problem(503, "gemini_request_failed")
                self._active = index
                return raw
        raise Problem(503, "gemini_keys_exhausted")

    def describe(self, image: bytes, mime: str, *, allow_external: bool = False):
        if allow_external is not True:
            raise Problem(403, "external_vision_not_allowed")
        if not image or len(image) > 6 * 1024**2:
            raise Problem(413, "vision_image_size")
        if not (
            (mime == "image/png" and image.startswith(b"\x89PNG\r\n\x1a\n"))
            or (mime == "image/jpeg" and image.startswith(b"\xff\xd8\xff"))
        ):
            raise Problem(415, "vision_image_format")
        body = {
            "systemInstruction": {"parts": [{"text": DESCRIPTION_PROMPT}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": "Describe this image in Vietnamese. Return only the requested JSON."
                        },
                        {
                            "inlineData": {
                                "mimeType": mime,
                                "data": base64.b64encode(image).decode("ascii"),
                            }
                        },
                    ],
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": ImageDescription.model_json_schema(),
                "maxOutputTokens": 2048,
            },
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        try:
            with (
                httpx.Client(
                    transport=self._transport,
                    timeout=45,
                    follow_redirects=False,
                    trust_env=False,
                ) as client,
            ):
                raw = self._request(client, url, body)
            data = json.loads(raw)
            if data.get("promptFeedback", {}).get("blockReason"):
                raise Problem(422, "gemini_blocked")
            candidates = data.get("candidates", [])
            if len(candidates) != 1 or candidates[0].get("finishReason") != "STOP":
                raise Problem(422, "gemini_incomplete_output")
            parts = candidates[0]["content"]["parts"]
            texts = []
            for part in parts:
                if part.get("thought") is True:
                    continue
                if not isinstance(part.get("text"), str):
                    raise Problem(422, "gemini_invalid_output")
                texts.append(part["text"])
            result = ImageDescription.model_validate_json("".join(texts))
        except httpx.HTTPError:
            raise Problem(503, "gemini_transport_failed") from None
        except (ValueError, KeyError, TypeError, AttributeError):
            raise Problem(422, "gemini_invalid_output") from None
        digest = hashlib.sha256(image).hexdigest()
        return VisualDescriptionDraft(
            provider="gemini",
            model=self.model,
            source_sha256=digest,
            image_sha256=digest,
            result=result,
        )
