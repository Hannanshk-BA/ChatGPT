# Per-agent model routing v1

The independent worker pool can now route each specialist role to a separately configured OpenAI-compatible endpoint and model. This permits, for example, a local coding model for implementation, a smaller local model for QA, and a hosted reasoning model for architecture or security review.

## Configuration

Copy `orchestration/model-routing.example.json` to a private local file such as `orchestration/model-routing.local.json`. Do not commit credentials. The JSON stores environment-variable names only; actual API keys and endpoint settings stay in environment variables.

Each profile supports:
- `base_url_env`: environment variable containing the API base URL.
- `model_env`: environment variable containing the model identifier.
- `api_key_env`: environment variable containing the API key. It may be unset for local endpoints.
- `timeout_env` and `max_tokens_env`: optional names for numeric settings.
- `remote_allowed`: must be true for a profile to use a remote endpoint.

`agent_profiles` maps specialist agent IDs to profiles. Unmapped agents use `default_profile`. Optional `fallback_profiles` maps a primary profile to an ordered list of alternative profiles. See the [provider failover guide](provider-failover.md); failover is disabled unless this map is configured.

## Execute

Preview the work plan without model calls:

```bash
python scripts/run_independent_team.py --approved-gate implementation
```

Execute with the example routing file:

```bash
python scripts/run_independent_team.py --routing orchestration/model-routing.local.json \
  --approved-gate implementation --execute --workers 4
```

Remote endpoints require both of these controls:
1. The selected profile has `remote_allowed: true`.
2. The operator supplies `--allow-remote-endpoint`.

Non-local endpoints must use HTTPS. Redirects are not followed. Review each provider's privacy terms, retention policy, model licence, and costs before sending source code or project data.

## Important limitations

- Each agent receives its own request and can use a different profile/model.
- A provider must implement the OpenAI-compatible chat-completions interface.
- This is model routing, not automatic provider discovery or model downloading.
- Workers still return reviewed patch proposals; they do not have direct shell, filesystem, GitHub, or deployment access.
- Human approval remains necessary before applying proposals or merging changes.
