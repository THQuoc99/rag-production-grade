"""Explicit external vision calls. No automatic fallback or document retrieval."""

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
    def __init__(self, model: str, key: SecretStr, *, transport=None):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", model):
            raise Problem(503, "gemini_model_required")
        if not key.get_secret_value().strip():
            raise Problem(503, "gemini_key_required")
        self.model, self._key, self._transport = model, key, transport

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
                client.stream(
                    "POST",
                    url,
                    json=body,
                    headers={"x-goog-api-key": self._key.get_secret_value()},
                ) as response,
            ):
                if response.status_code == 429:
                    raise Problem(503, "gemini_rate_limited")
                if response.status_code != 200:
                    raise Problem(503, "gemini_request_failed")
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 1024**2:
                        raise Problem(502, "gemini_output_limit")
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
