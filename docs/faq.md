# FAQ and applicant guidance

Owner: John Giles. Stream: `jobboard-faq-applicant-guidance`. Branch: `feature/faq-page`. Initial implementation: IJB-FAQ-0002, December 15, 2026 ICT.

## Design and evidence boundaries

- `/faq` is public informational content, without an account or a visitor receipt, analogous to `/terms`. It serves no listings, personal data or API access, and does not change visitor agreement enforcement for the board, visa directory, accounts or applications. Coordinator/legal-policy confirmation of this access decision is required before release.
- The FAQ uses native disclosures, keyboard focus, shared theme tokens and system-only appearance, with no JavaScript or theme choice. The light token block mirrors palette.css; review it if the shared palette changes. The navigation links are added to the existing React header/footer. No other account or billing behavior is changed.
- 42 questions in six categories, with full English, Vietnamese, Spanish and French drafts. All ten reading languages have localized FAQ navigation labels. Six other languages show an explicitly labeled English content fallback, not a claim of translation completion. Translation Audit must review terminology and translation accuracy, including the remaining locale plan.
- The FAQ links only to the board, maintained visa directory and updates, account/employer areas, current Terms of Use and the existing support address. It does not reproduce country-specific immigration rules or static employer pricing.

## Source review before release

| Subject | Source at base 65f4b7e1 | Pending source-owner confirmation |
| --- | --- | --- |
| Sources, availability, deadlines | App.tsx country filter, publisher collections, visitor terms, docs/source-coverage.md | Publisher Operations: coverage and update descriptions, route distinctions |
| Applications and privacy | JobModal.tsx, ApplicantAccount.tsx, docs/marketplace.md, visitor terms | Marketplace: current deployed features, privacy and free applicant / paid employer separation |
| Immigration | docs/visa-directory.md, routes/visa_directory.py, visitor terms | Visa Directory: general guidance, eligibility and authoritative sources |
| Safety and terms | backend/data/visitor_terms/2026-12-08/en.json | Coordinator: informational access, legal boundary; no changes to terms |
| Theme, navigation, translations | palette.css, existing site_language.py, App.tsx, TopNav.tsx | Growth, Translation Audit and Marketplace appearance change integration |
| Release | #160, #177, #199, coordinator register 0078 | Reliability: CI, browser and deployment recovery; coordinator: exclusive release window |

## Release checklist

- [ ] Source-owner reviews and translation coverage approved; verify FAQ links on the exact candidate.
- [ ] FAQ unit and isolated hosted browser checks pass, including guest and signed-in, keyboard, mobile/desktop, language, appearance and agreement protections.
- [ ] Existing marketplace, visitor agreement, translation and visa workflows pass on the exact candidate and actual current main integration.
- [ ] Coordinator grants eligible release window after billing priority/recovery; no manual deployment.
- [ ] Verify live revision, production links and guest/signed-in journeys; coordinate recovery and record evidence before returning the window.

No production deployment or worker approval claimed by the initial implementation.

## First regression and corrective candidate (IJB-FAQ-0004)

At head 5826eacab5fe4217b58c99f166013b57c7d96663, Marketplace, Translation and Visa Directory workflows passed. FAQ run 49447495307 failed in the unit tests (job 152212341098): Flask's render_template invoked the unused Flask-Login context processor, which raised Missing user_loader or request_loader. The browser step did not execute. Use the explicit Jinja rendering pattern already used by the Visa Directory rather than alter authentication. Also correct the template's dictionary items lookup, distinguish public FAQ reading from terms-gated job browsing, add Spanish and French draft text, and expand language fixtures. No corrected-head pass claimed before rerun.
