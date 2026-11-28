# Provider failover v1

Provider failover is opt-in. Add a `fallback_profiles` object to your private routing JSON to specify ordered alternatives for a primary profile:

```json
{
  "default_profile": "primary-local",
  "profiles": {
    "primary-local": {
      "base_url_env": "AI_TOOLKIT_BASE_URL",
      "model_env": "AI_TOOLKIT_MODEL",
      "api_key_env": "AI_TOOLKIT_API_KEY",
      "remote_allowed": false
    },
    "backup-local": {
      "base_url_env": "AI_TOOLKIT_BACKUP_BASE_URL",
      "model_env": "AI_TOOLKIT_BACKUP_MODEL",
      "api_key_env": "AI_TOOLKIT_BACKUP_API_KEY",
      "remote_allowed": false
    }
  },
  "fallback_profiles": {
    "primary-local": ["backup-local"]
  },
  "agent_profiles": {}
}
```

Fallbacks are tried in listed order. A fallback may itself have fallbacks; the router traverses the chain and skips profiles already visited, so cyclic configuration cannot cause an infinite loop. Unknown profiles, duplicate entries, and a profile falling back directly to itself are rejected at configuration load.

## When failover occurs

The router advances to the next configured profile only when the current provider exhausts its bounded retries and reports a transient failure:
- HTTP 429 (rate limited)
- HTTP 5xx
- network, connection, or timeout failure

Authentication/authorization errors, other HTTP 4xx responses, invalid endpoint configuration, malformed model responses, and invalid model output do **not** trigger failover. These usually require operator intervention, and silently switching providers could hide a configuration or permission problem.

## Important operator decisions

- Configure only compatible fallback models with sufficient capability for the agent's role. A fast coding model may not be an appropriate fallback for security review or architecture.
- Each fallback profile retains its own endpoint, model, credentials, and remote-endpoint opt-ins.
- Remote providers still require both profile-level `remote_allowed: true` and the CLI's `--allow-remote-endpoint` flag.
- Failover sends the same task prompt and project context to the fallback provider. Check its privacy, retention, model licence, and billing terms first.
- The router returns the selected provider's JSON result using the existing response shape. It does not automatically retry a task after receiving a malformed or semantically poor answer.
- Fallback is not enabled unless the operator explicitly adds entries to `fallback_profiles`.
- Agents continue to produce patch proposals; human review and explicit application remain required.
