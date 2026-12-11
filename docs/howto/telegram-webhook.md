# Set the Telegram webhook

1. In Telegram, create a bot with @BotFather. Keep the token private.
2. Set on the server (Render → Environment): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` (a long random string of letters, digits, `_` and `-`) and `TELEGRAM_BOT_USERNAME` (without the @). All three, or Telegram stays off.
3. In a PowerShell window that has the first two in its environment:

```
$hook = "https://api.telegram.org/bot$($env:TELEGRAM_BOT_TOKEN)"
Invoke-RestMethod -Method Post "$hook/setWebhook" -Body @{ url = "https://<api>/api/channels/telegram/webhook"; secret_token = $env:TELEGRAM_WEBHOOK_SECRET }
Invoke-RestMethod "$hook/getWebhookInfo"
```

Check that the URL is right and there is no `last_error_message`. The token is part of that address, so don't paste the output anywhere.

4. In the web app, connect Telegram, open the link and press Start. Send `/numbers`.

To stop updates: `Invoke-RestMethod -Method Post "$hook/deleteWebhook"`.
