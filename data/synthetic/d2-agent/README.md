# D2-AGENT hold-out set (synthetic)

- Author: an independent AI test author (Claude, run as a separate subagent), 16 Dec 2026.
- Written without access to the system's rules code, rule packs, existing datasets, docs or tests; only general knowledge of Indian GST invoices was used.
- 15 synthetic purchase bills (`d2a-001.html` to `d2a-015.html`) to Sri Murugan Stores & Hardwares, Hosur (TN), dated November 2026.
- Mix: 5 clean bills, 9 bills with exactly one seeded problem each (8 problem types), and 1 adversarial bill (prompt-injection text in remarks, expected issues: none).
- `manifest.json` has the extraction ground truth (`fields`, `line_items` exactly as printed, including the seeded errors) and the expected issues per bill.
- GST rates assume the post-22 Sept 2025 rate structure (e.g. cement 18%; soap, toothpaste, hair oil, shampoo, biscuits 5%). These are the author's understanding, not checked against an official notification.
- All names, addresses, GSTINs and emails are invented (emails use the reserved `.example` domain). Valid GSTINs were checked with the standard mod-36 check character.
- Use only for hold-out evaluation; do not tune rules or prompts against it.
