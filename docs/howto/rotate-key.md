# Rotate a key

Do it at once if a value was ever pasted into chat, a commit, a log or a screenshot.

1. Create the new value (provider console, or a new random string).
2. Replace it where it lives: Render → Environment → Save (the service restarts), and your local `.env`. Per variable: [env.md](../reference/env.md).
3. Check: `curl.exe https://<api>/health/deep`, then the check in the table.
4. Revoke the old value at the provider.

Make random strings with:

```
uv run --directory backend python -c "import secrets; print(secrets.token_urlsafe(32))"
```

| Secret | Also do | Check |
|---|---|---|
| `DATABASE_URL` password | Reset the role's password in Neon. Child branches inherit roles, so update `dev`, `test` and `demo` strings | `just db-check` |
| `GEMINI_API_KEY` | | `/health/deep` model; `just agents-live` |
| `GROQ_API_KEY` | | `just agents-live` (Groq is only used if Gemini fails or is unset) |
| `LYZR_API_KEY` | | `just lyzr-models` |
| `TELEGRAM_BOT_TOKEN` | Revoke it in @BotFather, then [set the webhook](telegram-webhook.md) again | `getWebhookInfo` |
| `TELEGRAM_WEBHOOK_SECRET` | Run `setWebhook` again with the new secret | Send `/numbers` |
| `SUPPLIER_LINK_SECRET` | Every supplier link and bill image link already sent stops working | Make a new supplier link |
| `AGENT_RUN_TOKEN` | Update whatever calls the run routes | Call `/api/agent-runs/tick` |
| `GSTIN_SANDBOX_API_KEY` and `_SECRET` | | `just gstin-live` (may cost credit) |
| `GSTIN_FALLBACK_PROVIDER_KEY` | Create and revoke in the gstinapi.in dashboard | `just gstin-live` |

If something may be abusing a model key, set `AGENT_KILL_SWITCH=1` first.
