"""Minimal OpenAI-compatible chat-completions adapter.

No agent tools, shell execution, or repository writes are supported. Transient
provider failures receive bounded retries. Network access is opt-in and
localhost-only unless the caller explicitly allows a remote HTTPS endpoint.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import time
import urllib.request
from dataclasses import dataclass
from typing import Any


class RuntimeErrorSafe(RuntimeError):
    """Expected, user-actionable runtime error."""


class ProviderUnavailable(RuntimeErrorSafe):
    """Provider could not serve a request because of a transient failure."""


@dataclass(frozen=True)
class RuntimeConfig:
    base_url: str = "http://127.0.0.1:11434/v1"
    model: str = ""
    api_key_env: str = "AI_TOOLKIT_API_KEY"
    timeout_seconds: int = 60
    max_output_tokens: int = 1800
    retry_attempts: int = 2
    retry_backoff_seconds: float = 0.5
    allow_remote_endpoint: bool = False

    @classmethod
    def from_env(cls, *, allow_remote_endpoint: bool = False) -> "RuntimeConfig":
        return cls(
            base_url=os.getenv("AI_TOOLKIT_BASE_URL", "http://127.0.0.1:11434/v1"),
            model=os.getenv("AI_TOOLKIT_MODEL", ""),
            api_key_env=os.getenv("AI_TOOLKIT_API_KEY_ENV", "AI_TOOLKIT_API_KEY"),
            timeout_seconds=int(os.getenv("AI_TOOLKIT_TIMEOUT_SECONDS", "60")),
            max_output_tokens=int(os.getenv("AI_TOOLKIT_MAX_OUTPUT_TOKENS", "1800")),
            retry_attempts=int(os.getenv("AI_TOOLKIT_RETRY_ATTEMPTS", "2")),
            retry_backoff_seconds=float(os.getenv("AI_TOOLKIT_RETRY_BACKOFF_SECONDS", "0.5")),
            allow_remote_endpoint=allow_remote_endpoint,
        )


def validate_endpoint(base_url: str, allow_remote: bool) -> str:
    parsed = urllib.parse.urlsplit(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise RuntimeErrorSafe("Endpoint must be an absolute HTTP(S) URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise RuntimeErrorSafe("Endpoint URL must not contain credentials, query, or fragment.")
    host = parsed.hostname.lower().rstrip(".")
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    is_local = host in local_hosts
    if parsed.scheme != "https" and not (parsed.scheme == "http" and is_local):
        raise RuntimeErrorSafe("Non-local endpoints must use HTTPS.")
    if not is_local and not allow_remote:
        raise RuntimeErrorSafe(
            "Remote model endpoint blocked. Use localhost or explicitly pass --allow-remote-endpoint."
        )
    path = parsed.path.rstrip("/")
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, path + "/chat/completions", "", ""))


class OpenAICompatibleRuntime:
    """Calls a configured OpenAI-compatible chat endpoint once per task."""

    def __init__(self, config: RuntimeConfig):
        self.config = config

    def _opener(self):
        # Redirects are deliberately not followed: credentials must not be
        # forwarded to a different host by an endpoint redirect.
        return urllib.request.build_opener(_NoRedirect())

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        api_key = os.getenv(self.config.api_key_env, "")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _validate_settings(self) -> str:
        if not 1 <= self.config.timeout_seconds <= 180:
            raise RuntimeErrorSafe("Timeout must be between 1 and 180 seconds.")
        if not 1 <= self.config.max_output_tokens <= 8192:
            raise RuntimeErrorSafe("Maximum output tokens must be between 1 and 8192.")
        if not 1 <= self.config.retry_attempts <= 4:
            raise RuntimeErrorSafe("Retry attempts must be between 1 and 4.")
        if not 0 <= self.config.retry_backoff_seconds <= 5:
            raise RuntimeErrorSafe("Retry backoff must be between 0 and 5 seconds.")
        return validate_endpoint(self.config.base_url, self.config.allow_remote_endpoint)

    def health_check(self) -> dict[str, Any]:
        """Probe the standard OpenAI-compatible GET /models endpoint."""
        endpoint = self._validate_settings().removesuffix("/chat/completions") + "/models"
        request = urllib.request.Request(endpoint, headers=self._headers(), method="GET")
        try:
            with self._opener().open(request, timeout=self.config.timeout_seconds) as response:
                raw = response.read(500_001)
        except urllib.error.HTTPError as exc:
            error_type = ProviderUnavailable if exc.code == 429 or 500 <= exc.code <= 599 else RuntimeErrorSafe
            raise error_type(f"Provider health check returned HTTP {exc.code}.") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ProviderUnavailable("Provider health check could not reach the configured endpoint.") from exc
        if len(raw) > 500_000:
            raise RuntimeErrorSafe("Provider health response exceeded the 500 KB safety limit.")
        try:
            envelope = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeErrorSafe("Provider health check returned invalid JSON.") from exc
        models = envelope.get("data") if isinstance(envelope, dict) else None
        if not isinstance(models, list):
            raise RuntimeErrorSafe("Provider health response must contain a data array.")
        return {"ok": True, "models_count": len(models)}

    def complete(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self.config.model.strip():
            raise RuntimeErrorSafe("Set the model environment variable for this provider profile.")
        endpoint = self._validate_settings()
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": self.config.max_output_tokens,
        }
        headers = self._headers()
        headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            endpoint, data=json.dumps(payload).encode("utf-8"),
            headers=headers, method="POST"
        )
        raw = b""
        for attempt in range(self.config.retry_attempts):
            try:
                with self._opener().open(request, timeout=self.config.timeout_seconds) as response:
                    raw = response.read(2_000_001)
                break
            except urllib.error.HTTPError as exc:
                retryable = exc.code == 429 or 500 <= exc.code <= 599
                if not retryable or attempt + 1 >= self.config.retry_attempts:
                    error_type = ProviderUnavailable if retryable else RuntimeErrorSafe
                    raise error_type(f"Model endpoint returned HTTP {exc.code}.") from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt + 1 >= self.config.retry_attempts:
                    raise ProviderUnavailable("Could not reach the configured model endpoint after retries.") from exc
            time.sleep(min(self.config.retry_backoff_seconds * (2 ** attempt), 5))
        if len(raw) > 2_000_000:
            raise RuntimeErrorSafe("Model response exceeded the 2 MB safety limit.")
        try:
            envelope = json.loads(raw.decode("utf-8"))
            content = envelope["choices"][0]["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeErrorSafe("Endpoint returned an invalid chat-completions response.") from exc
        if not isinstance(content, str) or not content.strip():
            raise RuntimeErrorSafe("Model returned an empty response.")
        try:
            result = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RuntimeErrorSafe("Model response was not valid JSON; no result was accepted.") from exc
        if not isinstance(result, dict):
            raise RuntimeErrorSafe("Model result must be a JSON object.")
        return result



class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
