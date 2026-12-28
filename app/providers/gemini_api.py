"""Bounded Gemini REST transport shared by vision and embedding adapters."""

import json
import re
from contextlib import nullcontext

import httpx
from pydantic import SecretStr

from app.core.errors import Problem


class GeminiAPI:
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

    def _request(self, client, url, body, *, method="POST"):
        order = tuple(range(self._active, len(self._keys))) + tuple(range(self._active))
        for index in order:
            with client.stream(
                method,
                url,
                **({"json": body} if body is not None else {}),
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

    def client(self):
        return httpx.Client(
            transport=self._transport,
            timeout=45,
            follow_redirects=False,
            trust_env=False,
        )

    def request_json(self, action, payload, *, client=None):
        if action not in {
            "countTokens",
            "embedContent",
            "batchEmbedContents",
            "generateContent",
            "getModel",
        }:
            raise Problem(503, "gemini_action_not_allowed")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}"
            + ("" if action == "getModel" else ":" + action)
        )
        try:
            with (
                nullcontext(client) if client is not None else self.client()
            ) as connection:
                return json.loads(
                    self._request(
                        connection,
                        url,
                        payload,
                        method="GET" if action == "getModel" else "POST",
                    )
                )
        except httpx.HTTPError:
            raise Problem(503, "gemini_transport_failed") from None
        except (ValueError, TypeError):
            raise Problem(422, "gemini_invalid_output") from None
