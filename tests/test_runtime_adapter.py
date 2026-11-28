import json
import os
import unittest
from unittest.mock import patch

from runtime.openai_compatible import (
    OpenAICompatibleRuntime,
    RuntimeConfig,
    RuntimeErrorSafe,
    validate_endpoint,
)
from runtime.prompts import build_prompts
from scripts.run_agent import validate_result


class RuntimeAdapterTests(unittest.TestCase):
    def test_local_endpoint_is_allowed(self):
        self.assertEqual(
            "http://127.0.0.1:11434/v1/chat/completions",
            validate_endpoint("http://127.0.0.1:11434/v1", False),
        )

    def test_remote_endpoint_requires_explicit_opt_in(self):
        with self.assertRaises(RuntimeErrorSafe):
            validate_endpoint("https://example.com/v1", False)
        self.assertEqual(
            "https://example.com/v1/chat/completions",
            validate_endpoint("https://example.com/v1", True),
        )

    def test_remote_http_is_rejected_even_with_opt_in(self):
        with self.assertRaises(RuntimeErrorSafe):
            validate_endpoint("http://example.com/v1", True)

    def test_prompt_marks_context_as_untrusted(self):
        system, user = build_prompts(
            role_text="Do useful analysis.",
            task={"id": "sample", "title": "Sample task"},
            project_context={"project": {"name": "Demo"}},
        )
        self.assertIn("untrusted reference data", system)
        self.assertIn("<task-data>", user)
        self.assertIn("<project-context>", user)

    def test_result_schema_rejects_unstructured_output(self):
        errors = validate_result({"status": "completed", "summary": "ok"})
        self.assertTrue(any("outputs" in error for error in errors))

    def test_model_response_is_parsed_as_json(self):
        envelope = {"choices": [{"message": {"content": json.dumps({
            "status": "completed",
            "summary": "Analysed task",
            "outputs": [],
            "assumptions": [],
            "open_questions": [],
            "risks": [],
            "next_tasks": []
        })}}]}
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return json.dumps(envelope).encode()
        config = RuntimeConfig(model="test-model")
        with patch("runtime.openai_compatible.urllib.request.build_opener") as opener:
            opener.return_value.open.return_value = FakeResponse()
            result = OpenAICompatibleRuntime(config).complete(
                system_prompt="system", user_prompt="user"
            )
        self.assertEqual("completed", result["status"])


if __name__ == "__main__":
    unittest.main()
