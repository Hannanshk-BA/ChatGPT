import json
import unittest
import urllib.error
from unittest.mock import patch

from runtime.openai_compatible import (
    OpenAICompatibleRuntime, RuntimeConfig, RuntimeErrorSafe,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, limit=-1):
        return self.payload[:limit]


class FakeOpener:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.requests = []
    def open(self, request, timeout):
        self.calls += 1
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return FakeResponse(outcome)


def completion_payload(value):
    return json.dumps({
        "choices": [{"message": {"content": json.dumps(value)}}]
    }).encode()


class ProviderRuntimeTests(unittest.TestCase):
    def config(self, **kwargs):
        values = {
            "base_url": "http://127.0.0.1:11434/v1",
            "model": "test-model",
            "retry_attempts": 2,
            "retry_backoff_seconds": 0,
        }
        values.update(kwargs)
        return RuntimeConfig(**values)

    def test_health_check_reads_models_array(self):
        opener = FakeOpener([b'{"data":[{"id":"test-model"}]}'])
        runtime = OpenAICompatibleRuntime(self.config())
        with patch("urllib.request.build_opener", return_value=opener):
            result = runtime.health_check()
        self.assertEqual({"ok": True, "models_count": 1}, result)
        self.assertEqual("GET", opener.requests[0].get_method())
        self.assertTrue(opener.requests[0].full_url.endswith("/v1/models"))

    def test_completion_retries_transient_server_error(self):
        opener = FakeOpener([
            urllib.error.HTTPError("http://localhost", 503, "unavailable", {}, None),
            completion_payload({"ok": True}),
        ])
        runtime = OpenAICompatibleRuntime(self.config())
        with patch("urllib.request.build_opener", return_value=opener), patch("time.sleep"):
            result = runtime.complete(system_prompt="system", user_prompt="task")
        self.assertEqual({"ok": True}, result)
        self.assertEqual(2, opener.calls)

    def test_completion_does_not_retry_non_transient_client_error(self):
        opener = FakeOpener([
            urllib.error.HTTPError("http://localhost", 401, "unauthorized", {}, None),
        ])
        runtime = OpenAICompatibleRuntime(self.config(retry_attempts=3))
        with patch("urllib.request.build_opener", return_value=opener):
            with self.assertRaisesRegex(RuntimeErrorSafe, "HTTP 401"):
                runtime.complete(system_prompt="system", user_prompt="task")
        self.assertEqual(1, opener.calls)

    def test_retry_attempt_limit_is_bounded(self):
        runtime = OpenAICompatibleRuntime(self.config(retry_attempts=5))
        with self.assertRaisesRegex(RuntimeErrorSafe, "between 1 and 4"):
            runtime.complete(system_prompt="system", user_prompt="task")

    def test_health_check_rejects_invalid_response_shape(self):
        opener = FakeOpener([b'{"models":[]}'])
        runtime = OpenAICompatibleRuntime(self.config())
        with patch("urllib.request.build_opener", return_value=opener):
            with self.assertRaisesRegex(RuntimeErrorSafe, "data array"):
                runtime.health_check()


if __name__ == "__main__":
    unittest.main()
