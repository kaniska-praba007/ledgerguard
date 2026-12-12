# Reset and seed the demo

All of it is synthetic.

| You want | Command |
|---|---|
| A fresh sample business through the API | `curl.exe -X POST https://<api>/api/businesses/sri-murugan/demo/reset -H "X-Person-Id: ramesh"` |
| The same, writing straight to the demo database | `just demo-load` (reads `.env.demo`; from a worktree: `just demo-load <full path to .env.demo>`) |
| The same, into your dev database | `just demo-load-dev` |
| The seeded client used by the upload pages | `just seed DEMO_DB` (the name of a variable holding the database URL) |
| Upload the three Hosur bills to a deployed API | `just demo-upload-hosur https://<api> <client id> --process` |

A reset deletes nothing: it makes a new copy, keeps the last 10 and retires older ones. Afterwards reload the web app; linked Telegram chats stay connected (`test_s3_telegram_the_link_survives_a_demo_reset`).

With `DEMO_MODE=1`, reading the snapshot for a date runs the agent steps due by then, once each. A file you upload to a sample business is read and checked but does not join the sample month ([ADR 5](../adr/0005-practice-uploads.md)).

To regenerate the sample files themselves: `just gen-sample`.
