# Outside services

Limits and prices were read from each provider's page on **11 December 2026**. They change: check the link before relying on one. "Not stated" means that page did not say. Rotation steps for every key: [rotate-key.md](../howto/rotate-key.md).

| Service | What for | Where the key lives | How to rotate |
|---|---|---|---|
| Render | Hosts the API | No key in this repo (dashboard sign-in) | |
| Vercel | Hosts the web app | No key in this repo (dashboard sign-in) | |
| Neon | Postgres | `DATABASE_URL` in Render and `.env` | Reset the role password, update every string |
| Gemini | Reads bills; words drafts | `GEMINI_API_KEY` | New key in AI Studio, replace, delete the old one |
| Groq | Second choice for drafts | `GROQ_API_KEY` | New key in the Groq console, replace, delete the old one |
| Lyzr | Optional runtime, sample data only | `LYZR_API_KEY` | New key in Lyzr Studio, replace, delete the old one |
| Sarvam | Planned (Hindi/Kannada text and voice). **Not used by the code yet** | `SARVAM_API_KEY` (reserved) | |
| Telegram | Chat channel | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` | @BotFather, then set the webhook again |
| Meta WhatsApp | **Not integrated.** A simulator is planned; today the owner sends drafts from their own WhatsApp through a `wa.me` link | No key | |
| Sandbox | GSTIN lookup, asked first (off by default) | `GSTIN_SANDBOX_API_KEY`, `GSTIN_SANDBOX_API_SECRET` | New pair in the Sandbox console, replace, delete the old one |
| gstinapi.in | GSTIN lookup fallback | `GSTIN_FALLBACK_PROVIDER_KEY` | Create and revoke in its dashboard |

Console wording for rotation is UNVERIFIED except for gstinapi.in, whose site says keys can be created and revoked from the dashboard.

## Free-tier limits

| Service | As stated | Source |
|---|---|---|
| Render | Free web service sleeps after 15 minutes without inbound traffic; waking takes about a minute; 750 instance hours per workspace per month | [render.com/docs/free](https://render.com/docs/free) |
| Vercel (Hobby) | Per month: 100 GB fast data transfer, 1,000,000 function invocations, 4 active CPU-hours; 100 deployments a day. The page read did not state a commercial-use rule: check the terms | [vercel.com/docs/plans/hobby](https://vercel.com/docs/plans/hobby) |
| Neon (Free) | 10 branches per project; 1 GB storage per project; 100 CU-hours per project per month; suspends after 5 idle minutes | [neon.com/docs/introduction/plans](https://neon.com/docs/introduction/plans) |
| Gemini | `gemini-3.8-flash` has a free tier; **free-tier data is used to improve Google's products** (paid tier: not). Free rate limits for this model: not stated. Paid prices: [unit-economics.md](../eval/unit-economics.md) | [pricing](https://ai.google.dev/gemini-api/docs/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) |
| Groq | Free-plan limits not stated on the page read (it showed Developer plan limits). Limits are per organisation | [console.groq.com/docs/rate-limits](https://console.groq.com/docs/rate-limits) |
| Lyzr | A free "Build" tier; no credit amount stated | [lyzr.ai/pricing](https://www.lyzr.ai/pricing) |
| Sarvam | ₹100 of free credits on signup, then pay as you go | [sarvam.ai/api-pricing](https://www.sarvam.ai/api-pricing) |
| Telegram | Bot messages cost nothing; about 1 message a second per chat and 30 a second overall; bots can download files up to 20 MB (our own upload limit is 5 MB) | [core.telegram.org/bots/faq](https://core.telegram.org/bots/faq) |
| Meta WhatsApp | Charged per delivered business message by category and market; 1,000 free service messages per number per month (from 1 October 2026) | [pricing](https://developers.facebook.com/docs/whatsapp/pricing) |
| Sandbox | A free trial is offered; amount and price per GSTIN search not stated | [sandbox.co.in/pricing](https://sandbox.co.in/pricing) |
| gstinapi.in | Up to 75 free credits (earned in steps); then from ₹199 for 250 lookups, plus GST; 60 requests a minute per key | [gstinapi.in/pricing](https://www.gstinapi.in/pricing) |

Because of Gemini's free-tier data use, only synthetic data may be sent on a free-tier key.
