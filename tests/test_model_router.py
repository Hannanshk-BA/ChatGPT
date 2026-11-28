import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from runtime.model_router import ModelRouter, ModelRoutingError
from runtime.openai_compatible import ProviderUnavailable, RuntimeErrorSafe

ROUTING = {
    "default_profile": "local",
    "profiles": {
        "local": {"base_url_env":"TEST_LOCAL_URL","model_env":"TEST_LOCAL_MODEL",
                  "api_key_env":"TEST_LOCAL_KEY","remote_allowed":False},
        "remote": {"base_url_env":"TEST_REMOTE_URL","model_env":"TEST_REMOTE_MODEL",
                   "api_key_env":"TEST_REMOTE_KEY","remote_allowed":True}
    },
    "agent_profiles": {"frontend-engineer":"local","architect":"remote"}
}


class ModelRouterTests(unittest.TestCase):
    def test_routes_agents_to_distinct_profiles(self):
        with patch.dict(os.environ, {
            "TEST_LOCAL_URL":"http://127.0.0.1:11434/v1",
            "TEST_LOCAL_MODEL":"local-coder",
            "TEST_REMOTE_URL":"https://models.example/v1",
            "TEST_REMOTE_MODEL":"reasoning-model"
        }, clear=False):
            router = ModelRouter(ROUTING, allow_remote_endpoint=True)
            local = router.runtime_for("frontend-engineer")
            remote = router.runtime_for("architect")
            self.assertEqual("local-coder", local.config.model)
            self.assertEqual("reasoning-model", remote.config.model)
            self.assertIsNot(local, remote)

    def test_remote_endpoint_requires_both_global_and_profile_opt_in(self):
        with patch.dict(os.environ, {
            "TEST_REMOTE_URL":"https://models.example/v1",
            "TEST_REMOTE_MODEL":"reasoning-model"
        }, clear=False):
            router = ModelRouter(ROUTING, allow_remote_endpoint=False)
            with self.assertRaises(ModelRoutingError):
                router.runtime_for("architect")

    def test_unknown_profile_is_rejected(self):
        bad = dict(ROUTING)
        bad["agent_profiles"] = {"architect":"missing"}
        router = ModelRouter(bad)
        with self.assertRaises(ModelRoutingError):
            router.profile_for("architect")

    def test_default_profile_is_used_for_unmapped_agent(self):
        router = ModelRouter(ROUTING)
        self.assertEqual("local", router.profile_for("new-agent"))

    def test_config_file_must_be_json_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"routing.json"
            path.write_text("[]")
            with self.assertRaises(ModelRoutingError):
                ModelRouter.from_file(path)

    def test_fallback_chain_is_ordered_and_deduplicated(self):
        routing = dict(ROUTING)
        routing["fallback_profiles"] = {
            "remote": ["local"],
            "local": ["remote"]
        }
        router = ModelRouter(routing)
        self.assertEqual(["remote", "local"], router.profile_chain_for("architect"))

    def test_unknown_fallback_profile_is_rejected(self):
        routing = dict(ROUTING)
        routing["fallback_profiles"] = {"remote": ["missing"]}
        with self.assertRaisesRegex(ModelRoutingError, "Fallbacks must name"):
            ModelRouter(routing)

    def test_transient_primary_failure_uses_configured_fallback(self):
        routing = dict(ROUTING)
        routing["fallback_profiles"] = {"remote": ["local"]}
        router = ModelRouter(routing)
        calls = []

        class FakeRuntime:
            def __init__(self, name):
                self.name = name
            def complete(self, **kwargs):
                calls.append(self.name)
                if self.name == "remote":
                    raise ProviderUnavailable("temporarily unavailable")
                return {"selected": self.name}

        def runtime_for_profile(name):
            return FakeRuntime(name)

        with patch.object(router, "runtime_for_profile", side_effect=runtime_for_profile):
            result = router.complete("architect", system_prompt="system", user_prompt="task")
        self.assertEqual({"selected": "local"}, result)
        self.assertEqual(["remote", "local"], calls)

    def test_non_transient_error_does_not_trigger_fallback(self):
        routing = dict(ROUTING)
        routing["fallback_profiles"] = {"remote": ["local"]}
        router = ModelRouter(routing)
        calls = []

        class FakeRuntime:
            def __init__(self, name):
                self.name = name
            def complete(self, **kwargs):
                calls.append(self.name)
                raise RuntimeErrorSafe("authentication failed")

        with patch.object(router, "runtime_for_profile", side_effect=lambda name: FakeRuntime(name)):
            with self.assertRaisesRegex(RuntimeErrorSafe, "authentication failed"):
                router.complete("architect", system_prompt="system", user_prompt="task")
        self.assertEqual(["remote"], calls)


if __name__ == "__main__":
    unittest.main()
