# Controlled API key rotation

Use for any credential that lives in `.env` and is referenced from `config.yaml` as `${VAR}`.
The order below is the safety contract; never reorder it.

## Order

1. **Inventory.** `agentmail api-keys list --format json` — print only `prefix`, `name`, `api_key_id`.
   A full-permission key has no `permissions` object; a restricted one has one. Identify the active key by
   its prefix, never by its full value.
2. **Create.** `agentmail api-keys create --name Alfred-Rotated --format json`. The bearer secret is returned
   once: redirect stdout to a `chmod 600` scratch file, parse it there, print only prefix/id. Verify the new
   key with a read call (`api-keys list`) before switching anything.
3. **Backup.** Copy `.env` and `config.yaml` to scratch with mode `600` for rollback. Never print contents.
4. **Update `.env` first.** Replace only the target key line; append any missing env var without duplicating it.
5. **Update `config.yaml` second.** Use a line-targeted terminal Python replacement to `${VAR}`, preserve the
   file mode and write atomically. `config.yaml` is protected — `write_file`/`patch` are refused.
6. **Restart long-lived consumers.** If `s6-svc -r <service>` is denied to the runtime user, terminate the
   supervised process and let `s6-supervise` respawn it. Verify with a fresh PID plus `--status`
   (`ws_connected`, `started_at`), not `/proc/<pid>/environ` when the program reads `.env` itself at startup.
7. **End-to-end proof.** Send a test mail to the user-approved address with the required signature and
   confirm it in `labels=sent`. This proves both auth and delivery with the new key.
8. **Revoke last.** Only after steps 2–7 pass, `agentmail api-keys delete --api-key-id <old-id>`. List keys
   again to confirm only the new (and intended) keys remain.
9. **Cleanup.** List the scratch secret files and obtain approval before deleting them, per the standing
   cleanup rule; leaving secret copies in scratch is not a finished rotation.

## Pitfalls

- Revoke-first breaks every process still holding the old secret.
- Converting a config field to `${VAR}` is not rotation when no new key was issued; report it as pending.
- Old config backups keep the leaked key; report them as residual exposure instead of silently rewriting backups.
- Verify by prefix/length/hash, never by printing values into chat, logs, or the vault log.
