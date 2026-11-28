"""Per-agent model routing using environment-backed endpoint profiles."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from runtime.openai_compatible import (
    OpenAICompatibleRuntime, ProviderUnavailable, RuntimeConfig, RuntimeErrorSafe,
)


class ModelRoutingError(ValueError):
    """Invalid or unavailable per-agent model route."""


class ModelRouter:
    def __init__(self, routing: dict[str, Any], *, allow_remote_endpoint: bool = False):
        profiles = routing.get("profiles")
        agent_profiles = routing.get("agent_profiles", {})
        default_profile = routing.get("default_profile")
        if not isinstance(profiles, dict) or not profiles:
            raise ModelRoutingError("Routing config must define at least one profile.")
        if not isinstance(agent_profiles, dict):
            raise ModelRoutingError("agent_profiles must be an object.")
        if not isinstance(default_profile, str) or default_profile not in profiles:
            raise ModelRoutingError("default_profile must name a configured profile.")
        fallback_profiles = routing.get("fallback_profiles", {})
        if not isinstance(fallback_profiles, dict):
            raise ModelRoutingError("fallback_profiles must be an object.")
        normalized_fallbacks: dict[str, list[str]] = {}
        for primary, fallbacks in fallback_profiles.items():
            if primary not in profiles or not isinstance(fallbacks, list):
                raise ModelRoutingError(f"Invalid fallback list for profile: {primary}")
            if any(not isinstance(item, str) or item not in profiles or item == primary for item in fallbacks):
                raise ModelRoutingError(f"Fallbacks must name other configured profiles: {primary}")
            if len(set(fallbacks)) != len(fallbacks):
                raise ModelRoutingError(f"Fallback profiles must be unique: {primary}")
            normalized_fallbacks[primary] = list(fallbacks)
        self.profiles = profiles
        self.agent_profiles = agent_profiles
        self.default_profile = default_profile
        self.fallback_profiles = normalized_fallbacks
        self.allow_remote_endpoint = allow_remote_endpoint
        self._runtimes: dict[str, OpenAICompatibleRuntime] = {}

    @classmethod
    def from_file(cls, path: Path, *, allow_remote_endpoint: bool = False) -> "ModelRouter":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelRoutingError(f"Cannot read model routing config: {exc}") from exc
        if not isinstance(data, dict):
            raise ModelRoutingError("Model routing config must be a JSON object.")
        return cls(data, allow_remote_endpoint=allow_remote_endpoint)

    def profile_for(self, agent_id: str) -> str:
        profile_name = self.agent_profiles.get(agent_id, self.default_profile)
        if not isinstance(profile_name, str) or profile_name not in self.profiles:
            raise ModelRoutingError(f"No valid model profile configured for agent: {agent_id}")
        return profile_name

    def runtime_for(self, agent_id: str) -> OpenAICompatibleRuntime:
        return self.runtime_for_profile(self.profile_for(agent_id))

    def runtime_for_profile(self, profile_name: str) -> OpenAICompatibleRuntime:
        if profile_name not in self.profiles:
            raise ModelRoutingError(f"Unknown model profile: {profile_name}")
        if profile_name in self._runtimes:
            return self._runtimes[profile_name]
        profile = self.profiles[profile_name]
        if not isinstance(profile, dict):
            raise ModelRoutingError(f"Model profile must be an object: {profile_name}")
        base_url_env = profile.get("base_url_env", "AI_TOOLKIT_BASE_URL")
        model_env = profile.get("model_env", "AI_TOOLKIT_MODEL")
        api_key_env = profile.get("api_key_env", "AI_TOOLKIT_API_KEY")
        if not all(isinstance(key, str) and key for key in (base_url_env, model_env, api_key_env)):
            raise ModelRoutingError(f"Environment variable names are invalid in profile: {profile_name}")
        try:
            timeout = int(os.getenv(profile.get("timeout_env", "AI_TOOLKIT_TIMEOUT_SECONDS"), "60"))
            max_tokens = int(os.getenv(profile.get("max_tokens_env", "AI_TOOLKIT_MAX_OUTPUT_TOKENS"), "1800"))
        except (TypeError, ValueError) as exc:
            raise ModelRoutingError(f"Invalid numeric runtime setting in profile: {profile_name}") from exc
        remote_allowed_by_profile = profile.get("remote_allowed", False) is True
        config = RuntimeConfig(
            base_url=os.getenv(base_url_env, "http://127.0.0.1:11434/v1"),
            model=os.getenv(model_env, ""),
            api_key_env=api_key_env,
            timeout_seconds=timeout,
            max_output_tokens=max_tokens,
            retry_attempts=int(os.getenv(profile.get("retry_attempts_env", "AI_TOOLKIT_RETRY_ATTEMPTS"), "2")),
            retry_backoff_seconds=float(os.getenv(profile.get("retry_backoff_env", "AI_TOOLKIT_RETRY_BACKOFF_SECONDS"), "0.5")),
            allow_remote_endpoint=self.allow_remote_endpoint and remote_allowed_by_profile,
        )
        try:
            runtime = OpenAICompatibleRuntime(config)
            # Validate endpoint before any worker starts sending requests.
            from runtime.openai_compatible import validate_endpoint
            validate_endpoint(config.base_url, config.allow_remote_endpoint)
        except RuntimeErrorSafe as exc:
            raise ModelRoutingError(f"Invalid endpoint for profile {profile_name}: {exc}") from exc
        self._runtimes[profile_name] = runtime
        return runtime

    def health_check_all(self) -> dict[str, Any]:
        results: dict[str, Any] = {}
        for profile_name in sorted(self.profiles):
            try:
                results[profile_name] = self.runtime_for_profile(profile_name).health_check()
            except (ModelRoutingError, RuntimeErrorSafe) as exc:
                results[profile_name] = {"ok": False, "error": str(exc)}
        return {"ok": all(item.get("ok") is True for item in results.values()), "profiles": results}

    def profile_chain_for(self, agent_id: str) -> list[str]:
        """Return the primary profile followed by configured, ordered fallbacks."""
        ordered: list[str] = []
        pending = [self.profile_for(agent_id)]
        while pending:
            profile_name = pending.pop(0)
            if profile_name in ordered:
                continue
            ordered.append(profile_name)
            pending[0:0] = self.fallback_profiles.get(profile_name, [])
        return ordered

    def complete(self, agent_id: str, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        last_error: ProviderUnavailable | None = None
        for profile_name in self.profile_chain_for(agent_id):
            try:
                runtime = self.runtime_for_profile(profile_name)
                return runtime.complete(system_prompt=system_prompt, user_prompt=user_prompt)
            except ProviderUnavailable as exc:
                last_error = exc
        if last_error is not None:
            raise last_error
        raise ModelRoutingError(f"No model profile available for agent: {agent_id}")
