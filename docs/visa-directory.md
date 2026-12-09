# Visa directory workstream

Initial review: 2026-12-09. Canonical destination list: backend/utils/countries.py
(ISO territories plus XK); no separate country roster. Initial editorial guides:
GB and HK. Every other destination is explicitly pending, not an inferred visa rule.
The guides contain English and Vietnamese summaries; the UI and liability notice
use all ten existing reading languages. Other guide translations remain pending
and are explicitly labelled as English fallback.

## Routes and data

- /boards/visas — searchable destination directory, subject to visitor agreement.
- /boards/visas/<ISO> — guide or pending status, linked from each vacancy page.
- /boards/visas/updates — confirmed changes, destination filter.
- /visa-updates.atom?country=HK — public read-only subscription (no visitor
  cookie required, contains notice and agreement link).
- /api/visa-directory — agreement-protected coverage/status report.
- backend/data/visa_guides.json — manually verified claims, original sources and
  heading locators; editorial verification date is separate from fetch date.
- backend/data/visa_transitions.json — approved substantive changes only. Empty
  on first deployment; fixtures never enter this file.

## Monitoring

The production Gunicorn worker starts a low-frequency daemon using the existing
persistent disk, not an additional paid service. It does no network work in page
requests. A filesystem lock and atomic JSON replacement protect state across worker
restarts. Sources are individually due every 24 hours, with backoff on failures.
Respect robots.txt, crawl delay, request rate, Retry-After, access denial; do not
follow unreviewed redirects or accept contracts. Verify returned content and anchor.
HTML text fingerprints ignore markup/whitespace changes. PDF sources need a
separate verified extraction adapter before onboarding. Broad page changes are
candidates, not legal determinations. The first successful check establishes a
baseline without a feed item. Failed checks retain the last known guidance.

A source review log contains exact old/new fingerprints. Examine the changed
official passage, distinguish dates, identify the affected traveler, and confirm
that replacement text is correct. For a confirmed change affecting one claim,
append an editorial record to visa_transitions.json:
country, source, before, after, claim, affected, summary, heading, url,
announced (or null), effective (or null), replacement (language-text map),
reviewed (ISO date). URL must be the exact configured source or its fragment.
The next successful matching check applies the replacement and emits exactly one
notice. Unknown changes stay in review. Before supporting changes affecting
multiple claims at once, extend the transition schema to atomically replace all
affected claims. Do not auto-approve guesses or accept publisher obligations.
Any new source requires checking access/reuse terms, authority and anchor.

## Rollout criteria

Run targeted tests, build, verify production deployment, agreement, navigation,
locale persistence, guide links, Atom and successful scheduled fetches. Coverage
counts must distinguish editorially verified, monitored successfully, pending and
failed. The initial phase has no confirmed historical changes and no test notice
in production. Remaining work: all destination guides, remaining guide translations,
more targeted source extraction (including PDFs and structured official amendments),
multi-claim updates, and confirmation of real scheduled production checks.
