import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from runtime.model_router import ModelRouter, ModelRoutingError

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


if __name__ == "__main__":
    unittest.main()
