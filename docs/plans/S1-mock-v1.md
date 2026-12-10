# S1-mock-v1 plan

Lane: C · Issue: none (user brief, 10 Dec 2026) · Author: kaniskapraba-007 · Date: 2026-12-10

## Goal
A clickable mock of the 9 must-have screens from the mock brief (`docs/research/00-summary.md`), inside `web/`, running offline with `NEXT_PUBLIC_USE_MOCK=true`. It is built to become the real UI when wired to the API: screens read through a `StoryRepo` interface, and the mock implementation lives in `web/src/lib/mock/story/`.

## Scenarios and requirements covered
Storyboard steps 1–9 and the 5 signature moments of the mock brief. Bills: `hosur-013` (bill 0457) and `hosur-004` (cement at the old 28%, NS-26) from `data/synthetic/d1-hosur/manifest.json`.

## Contracts touched
None. No backend change. Mock data is shaped to line up with `schemas/decision_card.schema.json` (evidence, rule pack, proposed action, approval) so Friday's wiring is a mapping, not a redesign.

## Screens
| Screen | Route (under `/[locale]`) | Storyboard step | Signature moment |
|---|---|---|---|
| O1 Khata page | `/khata` | 5, 6, 8 | #3 red line (14 Dec), #4 stamp (20 Dec) |
| O2 Capture read-back | `/capture` | 1 | — |
| O3 Chase card | `/chase/0457` | 3 | #1 |
| O3b WhatsApp hand-off | `/chase/0457/send` | 3 | #1 |
| O4 Someone used your number | `/unknown/ims-tiles` | between 3 and 5 (10 Dec) | #2 |
| O5 "Why?" drawer | sheet on O1/O3/O7, and `/why/0457` | 4 | — |
| O7 Case closed | `/closed/0457` | 9 | #5 |
| M1 Upload centre | `/munim/uploads` | 2 | — |
| C2 Exception Passport (CA) | `/ca/passport/sms-2026-11` | 7 | — |

Demo stepper dates: 9 Dec, 10 Dec, 11 Dec, 14 Dec, 20 Dec, 14 Jan.

## Decisions (user, 10 Dec 2026)
1. Cement at 28% is `hosur-004` with its manifest figures, held out of the four numbers until the supplier reissues it. Shown on O2 and C2 as "bill says 28%, rule says 18%". Bill 0457 is `hosur-013`. No invented bill figures.
2. Six stepper dates (10 Dec added for O4).
3. WhatsApp: the no-number `wa.me/?text=` form, so no real person can be messaged by a test click.
4. "11 minutes" is an illustrative story figure, kept in one fixture and marked as sample.
5. The owner's "Why?" is plain language; section and rule references sit under a "For your CA" expander.
6. Default language by persona: owner Tamil, munim Tamil, CA English. The switcher always works.
7. M1 shows bank statements as "coming soon" (roadmap).

## Figures and their sources
- Four numbers (₹90,600 · ₹59,000 · ₹9,000 · ₹31,600) and ₹22,600: R2 §9.3–9.4. Fixtures, not computed in the browser.
- Bill 0457 and the cement bill: manifest fields, copied as strings.
- Unknown IMS record (tiles ₹40,000, ₹7,200 tax): R8 §5.1 step 7.
- P5 own-shop tiles ₹3,600: R2 §9.2.
- 11 minutes: R8 §5.1 step 13, illustrative.

## Language
- `ta` added and made the default locale; switcher order ta, kn, hi, en.
- New screens' copy lives in `web/messages/story/<locale>.ts` (TypeScript, so each non-English block carries a `NEEDS NATIVE REVIEW` comment, and a missing key fails the build). The existing JSON chrome gains `ta.json`, flagged in its `_review` key.

## Steps
0. Foundation: locales, tokens and fonts, route groups (`(app)` keeps the existing bill screens), owner and desk shells, persona switch, demo stepper, story data and repo.
1. O1 · 2. O3 + O3b · 3. O5 · 4. O4 · 5. O2 + mic · 6. O7 · 7. M1 · 8. C2. Each commit passes `npm.cmd run lint` and `npm.cmd run build`.

## Out of scope
Backend, real speech, real uploads (M1 accepts a file in the browser only and labels it USER-UPLOADED), roadmap screen, O6/O8/O9.

## Risks / open questions
- All Tamil, Kannada and Hindi copy is an R9-style draft and needs native review before any external demo.
- The four numbers come from R2 §9, whose purchase list is not the same as the `d1-hosur` bills. Only 0457 and the cement bill are shared. Aligning the two is a lane B task.
- The R8 voice line ("Krishnagiri dealer, 120 bags") is replaced by one that matches `hosur-004` (Kaveri Agencies, 69 bags).
