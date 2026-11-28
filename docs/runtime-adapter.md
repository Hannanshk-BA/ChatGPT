# Runtime Adapter v1

## What this delivers

The adapter connects one registered specialist role to an OpenAI-compatible chat-completions endpoint. It sends a bounded task, role instructions, and project context, then accepts a structured JSON analysis result.

It is intentionally **analysis-only**. The model has no tools, shell, GitHub API, file-write capability, deployment access, or authority to approve gates. It cannot make code changes. This is the first safe runtime boundary, not yet a fully autonomous multi-agent system.

## Modes

- Dry-run (default): loads task/agent/context, assembles prompts, and makes no network call.
- Execute: `--execute` makes one model request to the configured endpoint.
- Local endpoint: defaults to `http://127.0.0.1:11434/v1` (for a locally running OpenAI-compatible server).
- Remote endpoint: requires HTTPS and the explicit `--allow-remote-endpoint` flag.

## Configuration

Set these environment variables in the runtime environment; never commit them:

| Variable | Purpose | Default |
|---|---|---|
| `AI_TOOLKIT_BASE_URL` | OpenAI-compatible API base URL | `http://127.0.0.1:11434/v1` |
| `AI_TOOLKIT_MODEL` | Model identifier served by the endpoint | Required |
| `AI_TOOLKIT_API_KEY` | Optional bearer token | Empty |
| `AI_TOOLKIT_API_KEY_ENV` | Name of environment variable containing token | `AI_TOOLKIT_API_KEY` |
| `AI_TOOLKIT_TIMEOUT_SECONDS` | Request timeout | 60 |
| `AI_TOOLKIT_MAX_OUTPUT_TOKENS` | Output token ceiling | 1800 |

A local server may still have model-specific terms and resource costs. The toolkit code's licence does not license model weights. Review model code, weights, and terms separately. A remote provider may charge for inference and receives the task/context sent to it; review its privacy and pricing terms before use.

## Example

Dry-run (no model request):

```bash
python scripts/run_agent.py --task-id define-product-scope
```

Execute against a local OpenAI-compatible endpoint:

```bash
AI_TOOLKIT_MODEL=<your-local-model-id> python scripts/run_agent.py --task-id define-product-scope --execute
```

Execute against a remote HTTPS endpoint only after reviewing privacy and pricing:

```bash
AI_TOOLKIT_BASE_URL=<your-https-endpoint>/v1 \
AI_TOOLKIT_MODEL=<provider-model-id> \
AI_TOOLKIT_API_KEY=<set-in-secret-environment> \
python scripts/run_agent.py --task-id define-product-scope --execute --allow-remote-endpoint
```

Do not paste real API keys into chat, source files, command history, or screenshots. Prefer your environment's secret manager. Avoid putting secrets directly in shell command lines.

## Security controls and limitations

- Dry-run is the default; model calls require explicit `--execute`.
- Remote endpoints require HTTPS and explicit opt-in.
- Redirects are not followed; credentials are not embedded in URLs.
- Request timeout and response size are bounded.
- Context and task data are marked untrusted in the prompt.
- Model output must be valid JSON with a strict result shape.
- The model receives no tools and cannot write repository files.
- No automatic retries, agent loops, task status mutation, or cross-agent delegation.
- A model response is untrusted and must be reviewed; it is not evidence that work or tests were performed.
- The adapter is a local CLI. ChatGPT's GitHub connector does not run this code or provide a local model endpoint.

## Next steps

A later release can add a mock runtime for offline end-to-end orchestration tests, durable run records, explicit approval records, and separately reviewed tool adapters. Tool execution and repository write permissions must remain disabled by default.
