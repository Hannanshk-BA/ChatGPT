# Provider runtime health and resilience

The OpenAI-compatible adapter supports a provider connectivity check and bounded retries for transient failures.

## Check configured providers

Set the environment variables referenced by your routing file, then run:

```bash
python scripts/run_independent_team.py --check-providers
```

For profiles explicitly configured to use remote HTTPS endpoints, pass the second opt-in:

```bash
python scripts/run_independent_team.py --check-providers --allow-remote-endpoint
```

The command probes each configured profile through the standard `GET /models` endpoint and prints a JSON report. A failed profile makes the command exit with status 1. The check does not send a prompt or modify project files.

## Retry controls

Optional environment variables:
- `AI_TOOLKIT_RETRY_ATTEMPTS`: total attempts, from 1 to 4; default 2.
- `AI_TOOLKIT_RETRY_BACKOFF_SECONDS`: initial delay, from 0 to 5 seconds; default 0.5. Delays grow exponentially and are capped at 5 seconds.

Retries are limited to HTTP 429, HTTP 5xx, and transport failures. Other HTTP errors fail immediately. Redirects are never followed. Error messages do not include response bodies or authorization headers.

## Response and privacy boundaries

- Requests use the configured model profile and API key environment variable.
- Responses are size-limited and must contain a JSON object in the assistant message.
- The runtime does not log prompts, model responses, or API keys.
- A health check only confirms that the provider's models endpoint responds with a `data` array; it does not prove that a selected model can successfully complete a task.
- Provider calls may transmit prompts and project context to that provider. Review provider privacy, retention, licence, and billing terms before enabling a remote endpoint.
- Agent patch proposals still require human review and explicit application. See the [provider failover guide](provider-failover.md) for opt-in alternative-provider routing.
