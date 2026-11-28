# Providers & Model Aliases

Set via `hermes model` (picker) or `hermes setup`. 35+ provider profiles ship as
plugins under `plugins/model-providers/`; user plugins of the same name override.
Full docs: https://hermes-agent.nousresearch.com/docs/integrations/providers

### Providers

| Provider | Auth | Key env var(s) |
|----------|------|----------------|
| openrouter | API key | `OPENROUTER_API_KEY` |
| anthropic | API key | `ANTHROPIC_API_KEY` (also `CLAUDE_CODE_OAUTH_TOKEN`) |
| nous | OAuth device code | `hermes auth add nous` (or `NOUS_API_KEY`) |
| openai-codex | OAuth | `hermes auth add openai-codex` |
| qwen-oauth | OAuth | `hermes auth add qwen-oauth` |
| minimax-oauth | OAuth | `hermes auth add minimax-oauth` |
| copilot | Token | `COPILOT_GITHUB_TOKEN` / `GH_TOKEN` (Copilot device flow — `gh auth login` tokens do NOT work) |
| copilot-acp | External CLI | Copilot CLI on PATH or `COPILOT_CLI_PATH` |
| gemini | API key | `GOOGLE_API_KEY` or `GEMINI_API_KEY` |
| xai | API key | `XAI_API_KEY` (SuperGrok OAuth also supported) |
| deepseek | API key | `DEEPSEEK_API_KEY` |
| zai (GLM) | API key | `GLM_API_KEY` / `ZAI_API_KEY` |
| minimax / minimax-cn | API key | `MINIMAX_API_KEY` / `MINIMAX_CN_API_KEY` |
| kimi-coding / -cn | API key | `KIMI_API_KEY` / `KIMI_CN_API_KEY` |
| alibaba (+coding-plan) | API key | `DASHSCOPE_API_KEY` / `ALIBABA_CODING_PLAN_API_KEY` |
| xiaomi | API key | `XIAOMI_API_KEY` |
| huggingface | Token | `HF_TOKEN` |
| fireworks / novita / nvidia / deepinfra / gmi / arcee / stepfun / upstage / kilocode / ai-gateway / opencode-zen / opencode-go / ollama-cloud | API key | `<NAME>_API_KEY` |
| bedrock / vertex / azure-foundry | Cloud SDK / key | AWS SDK creds / Vertex ADC / `AZURE_FOUNDRY_API_KEY` |
| custom | Config | `model.base_url` + `model.api_key` in config.yaml |

Multiple credentials per provider pool and rotate automatically (`hermes auth`).
Fallback chain when the primary fails: `hermes fallback add|remove|list`.

**Nous Portal on two machines (desktop + VPS):** never fix a broken VPS login by
copying `auth.json` from the desktop — that shares one refresh token across both
machines and refresh-token rotation can knock one offline whenever the other
refreshes. Give each machine its own device-code login:
`hermes auth add nous --type oauth --no-browser --label VPS` (prints a URL + code
to approve in any browser). In practice this replaces the same-email credential
rather than adding a second row, which is the desired result once each machine
has its own pair. Verify with `hermes auth list` + `hermes portal status`, and
confirm the two access tokens carry different `sid` claims (decode the JWT
payload) before declaring the split done. Do not echo tokens into chat/logs.
After the switch, send one minimal inference request with each token: if the
older machine's token stops authenticating, stop and report instead of copying
tokens back and forth.

**Cron failures that look like a Gemini outage:** jobs with `model: null,
provider: null` use config.yaml's default provider. If Nous auth is missing,
the scheduler logs `primary provider resolve failed (auth: ...)` and falls back
to `fallback_providers` (often Gemini), so a Gemini 429 in `last_error` can be
a symptom rather than the root cause. Grep the gateway error log for
`primary provider resolve failed` before blaming the fallback provider; restore
the primary credential and verify the next scheduled run.

### User-defined model aliases

Work with `/model <name>` in CLI and every gateway platform. Resolved by
`hermes_cli/model_switch.py::resolve_alias()`; user aliases are checked BEFORE
the built-in table, so a user `sonnet`/`grok` shadows the built-in.

```yaml
# Full form
model_aliases:
  fav:
    model: claude-sonnet-4.6
    provider: anthropic
  local-qwen:
    model: qwen3.5:397b
    provider: custom
    base_url: "https://ollama.com/v1"
  theta:
    model: theta-1
    provider: custom
    base_url: "https://theta.example.com/v1"
    key_env: THETA_API_KEY        # or: api_key: "${THETA_API_KEY}"

# Short form ("provider/model"), also via CLI:
#   hermes config set model.aliases.fav openrouter/anthropic/claude-sonnet-4.6
model:
  aliases:
    fav: openrouter/anthropic/claude-sonnet-4.6
```

`/model fav` — session-scoped; add `--global` to persist as default.

An alias with its own `base_url` authenticates with its own credential
(`api_key`, which also accepts a `"${VAR}"` reference, or `key_env`). With
neither set the key is resolved from the alias HOST, never carried over from
the provider that was active before the switch.

Built-in aliases (catalog-resolved against the active provider): `sonnet`,
`opus`, `haiku`, `claude`, `gpt5`, `gpt`, `codex`, `o3`, `o4`, `gemini`,
`deepseek`, `grok`, `llama`, `qwen`, `minimax`, `nemotron`, `kimi`, `glm`,
`step`, `mimo`, `trinity`.

### Connecting a self-hosted Ollama instance

Ollama runs as a Docker container or native service on a VPS. To connect it to Hermes:

1. **Pull a model** on the VPS:
   ```bash
   docker exec <ollama-container> ollama pull llama3.2
   # or: ollama pull llama3.2 (if native)
   ```

2. **Verify the API endpoint** is reachable from the Hermes container:
   ```bash
   curl -s http://VPS_IP:PORT/api/tags
   # Should return {"models":[...]}
   ```
   Note: Ollama's internal port is 11434, but the host-mapped port may differ (e.g., 32770). Check `docker ps` for the actual mapping.

3. **Add as model alias** in config.yaml:
   ```yaml
   model_aliases:
     ollama:
       model: llama3.2:latest
       provider: custom
       base_url: "http://VPS_IP:PORT/v1"
       api_key: ""  # Ollama doesn't require auth
   ```
   Or via CLI: `hermes config set model_aliases.ollama.model 'llama3.2:latest'` etc.

4. **Test:** `hermes -m ollama -z "test query"` — should resolve alias and get response.

5. **Switch mid-session:** `/model ollama` (session-scoped) or `--global` to persist.

**Pitfalls:**
- Port must be accessible from the Hermes container. If connection refused, check the VPS provider's cloud firewall (not just ufw).
- Ollama must have at least one model pulled; empty models list → inference fails.
- The `api_key` field must be explicitly set to empty string `""`, not omitted.

### Vision provider troubleshooting

If `vision_analyze` fails with `401 - User not found` on OpenRouter:
1. **Check API key length.** OpenRouter keys are ~70+ chars (`sk-or-v1-...`). A 21-char key is truncated/invalid.
2. **Test the key:** `curl -s https://openrouter.ai/api/v1/models -H "Authorization: Bearer $KEY"` — 200 means key is valid for listing, but vision inference may still fail.
3. **Workaround:** Switch vision provider to `nous` (if OAuth token is valid in auth.json):
   ```bash
   hermes config set auxiliary.vision.provider nous
   ```
   Nous vision works with the existing OAuth token without needing an API key.
4. **Alternative:** Fix the OpenRouter key in `.env` (full `sk-or-v1-...` key) and switch back to `openrouter`.

**Note:** OpenRouter can list models (200 OK) even with a partial/invalid key, but inference endpoints are stricter and return 401. A key that "works" for one endpoint may not work for another.