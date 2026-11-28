"""Minimal OpenAI-compatible chat-completions adapter.

No agent tools, shell execution, repository writes, or automatic retries are
supported. Network access is opt-in and localhost-only unless the caller
explicitly allows a remote HTTPS endpoint.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


class RuntimeErrorSafe(RuntimeError):
    """Expected, user-actionable runtime error."""


@dataclass(frozen=True)
class RuntimeConfig:
    base_url: str = "http://127.0.0.1:11434/v1"
    model: str = ""
    api_key_env: str = "AI_TOOLKIT_API_KEY"
    timeout_seconds: int = 60
    max_output_tokens: int = 1800
    allow_remote_endpoint: bool = False

    @classmethod
    def from_env(cls, *, allow_remote_endpoint: bool = False) -> "RuntimeConfig":
        return cls(
            base_url=os.getenv("AI_TOOLKIT_BASE_URL", "http://127.0.0.1:11434/v1"),
            model=os.getenv("AI_TOOLKIT_MODEL", ""),
            api_key_env=os.getenv("AI_TOOLKIT_API_KEY_ENV", "AI_TOOLKIT_API_KEY"),
            timeout_seconds=int(os.getenv("AI_TOOLKIT_TIMEOUT_SECONDS", "60")),
            max_output_tokens=int(os.getenv("AI_TOOLKIT_MAX_OUTPUT_TOKENS", "1800")),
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

    def complete(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self.config.model.strip():
            raise RuntimeErrorSafe("Set AI_TOOLKIT_MODEL to the model name served by your endpoint.")
        if not 1 <= self.config.timeout_seconds <= 180:
            raise RuntimeErrorSafe("Timeout must be between 1 and 180 seconds.")
        if not 1 <= self.config.max_output_tokens <= 8192:
            raise RuntimeErrorSafe("Maximum output tokens must be between 1 and 8192.")

        endpoint = validate_endpoint(
            self.config.base_url, self.config.allow_remote_endpoint
        )
        api_key = os.getenv(self.config.api_key_env, "")
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": self.config.max_output_tokens,
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            # Redirects are deliberately not followed: a configured endpoint
            # must answer directly rather than redirecting credentials elsewhere.
            opener = urllib.request.build_opener(_NoRedirect())
            with opener.open(request, timeout=self.config.timeout_seconds) as response:
                raw = response.read(2_000_001)
        except urllib.error.HTTPError as exc:
            raise RuntimeErrorSafe(f"Model endpoint returned HTTP {exc.code}.") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeErrorSafe(f"Could not reach model endpoint: {exc}") from exc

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
