# Jobboard all-branch check of the Dec 5–7 silence window — IJB-EXT-PROV-0049

Purpose: to test PMR-046 (principal review PMR-18, 06750be). PMR-046 says IJB-EXT-026's 69.8 h silence covers chat-authored commits only, because scheduled bot commits continued.

Method (D):
- Ran `git fetch --shallow-since=2026-12-04` on all 137 branches of CodeDiggs/jobboard on 2026-12-12, about 17:20 UTC.
- Listed every unique commit, on any branch, with committer time in the window 2026-12-05T00:35:55Z to 2026-12-07T22:24:13Z. That window is the gap reported in IJB-EXT-026.

| Commit | Committer time (UTC) | Author | Branch(es) containing it |
|---|---|---|---|
| 7d54cd8 | 2026-12-05T00:56:07+00:00 | github-actions[bot] | mission-editions |
| 86bd946 | 2026-12-05T09:00:58+00:00 | github-actions[bot] | mission-editions |
| b7c5f1f | 2026-12-05T17:58:23+00:00 | github-actions[bot] | mission-editions |
| 3d04f14 | 2026-12-06T00:00:26+00:00 | github-actions[bot] | mission-editions |
| bd50507 | 2026-12-06T07:28:05+00:00 | github-actions[bot] | mission-editions |
| ea99db2 | 2026-12-06T17:05:54+00:00 | github-actions[bot] | mission-editions |
| 54ca646 | 2026-12-06T23:20:21+00:00 | github-actions[bot] | mission-editions |
| eb8324b | 2026-12-07T08:02:46+00:00 | github-actions[bot] | mission-editions |
| ae34c1e | 2026-12-07T21:51:00+00:00 | github-actions[bot] | mission-editions |
| b3829b6 | 2026-12-07T22:24:02+00:00 | CodeDiggs | coordination/dec8-nav-publisher-decisions |

## Reading

- **9 of 10** commits in the window are `github-actions[bot]` "Publish verified country-office vacancies" commits on `mission-editions`. That is scheduled automation, which continued throughout.
- **1 of 10** is a shared-account commit, `b3829b6`, at 22:24:02Z Dec 7. It is the branch commit of PR #97, which opened 11 seconds later, so it marks the end of the gap.
- The latest shared-account commit before the gap is `336c825` at 2026-12-05T00:35:54Z, the commit of PR #96.
- **Corrected statement:** across all branches, Jobboard had **no chat-authored (shared-account) commit for about 69.8 h**, from Dec 5 00:35:54Z to Dec 7 22:24:02Z. Scheduled automation kept committing.
- "Repository silence" (IJB-EXT-026 as first worded) was therefore inexact. The silence was in chat-driven work, not in the repository.
