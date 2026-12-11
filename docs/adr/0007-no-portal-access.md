# 7. No portal passwords, no scraping

Status: accepted.

**Context.** Reading the GST portal automatically would mean holding a business's password or scraping pages, which is a security risk for the business and fragile for us.

**Decision.** We never ask for or store GST portal credentials and never scrape it. Government data arrives as files a person downloads and imports (GSTR-2B, IMS view, GSTR-1). GSTIN lookups go to outside APIs, off by default, with consent and a daily cap. What a person does on the portal is recorded by that person.

**Consequences.** Data is only as fresh as the last import, so the app shows its date and will not move a case on a stale list. The imported file layouts are UNVERIFIED.
