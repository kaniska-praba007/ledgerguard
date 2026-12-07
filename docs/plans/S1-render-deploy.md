# S1-render-deploy plan

Lane: C (deploy config) and A (rate limit) · Issue: #3 · Author: kaniskapraba-007 · Date: 2026-12-07

## Goal
Day 1 ends with the backend on a live URL (Render free web service, Singapore, Neon demo branch).

## Scenarios and requirements covered
RQ-01 (demo data reachable through the deployed API)

## Contracts touched
`POST /documents` and `POST /documents/{id}/process` can now answer 429. One PR at the owner's request.

## Steps
1. `Dockerfile` (uv, `uv.lock`), `.dockerignore`, `render.yaml`; no migrations at startup. A CI job builds the image and calls `/health`.
2. `backend/app/ratelimit.py`: in-memory sliding hour, per `client_id` and per client IP. Tests in `test_s1_ratelimit.py`.
3. `.github/workflows/keep-warm.yml`: manual dispatch; schedule commented out.
4. `just demo-upload <url>`: d1-001, d1-004, d1-012. Test in `test_s1_demo_upload.py`.
5. `docs/reference/neon-setup.md` step 9.

## Out of scope
Authentication (owner decision: no access token for now), running migrations from the host, the web app's handling of 429.

## Risks / open questions
- The counters live in one process: a restart or spin-down resets them.
- Render does not document its client-IP headers; `CF-Connecting-IP` is taken from developer reports.
- Render's docs list `singapore` and do not exclude it for free services; confirm at creation.
