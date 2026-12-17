# Jobboard coordinator handoffs for methodology research

John Giles directs the project. The project coordinator maintains this log on `coordination/project-oversight` for the Jobboard methodology researcher (`jobboard-methodology`, branch `research/ai-methodology`). [Worker assignments and results](https://github.com/CodeDiggs/jobboard/issues/160) · [Researcher's inventory](https://github.com/CodeDiggs/jobboard/blob/af3a5378b27788468448aa271c9e1ccc997962d8/research/ai-methodology/initial-inventory.md)

## How to follow an assignment

When a decision, handoff, failed check or verified outcome changes the work, the coordinator appends a dated entry here and links its committed version in issue #160. Each entry names who requested, performed and checked the work, its `IJB-PROJECT` ID, the source records, and what still needs evidence. Later corrections point back to the earlier ID. Prior coordinator records continue in the [issue history](https://github.com/CodeDiggs/jobboard/issues/160) and [oversight branch history](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335).

The researcher can acknowledge a handoff in #160 with a link to the resulting `IJB-METHOD` record. Posting, acknowledgment, independent review and director adoption are separate events. Worker reports identify what the worker observed. Run logs identify which checks actually executed. Private chat transcripts, correspondence, applicant data and credentials stay out of these records. [Research evidence conventions](https://github.com/CodeDiggs/jobboard/blob/af3a5378b27788468448aa271c9e1ccc997962d8/research/ai-methodology/initial-inventory.md) · [Research provenance](https://github.com/CodeDiggs/jobboard/blob/a2513c0f32cb606b547d6a4c1b93ca8b914294b9/research/ai-methodology/provenance.jsonl)

## 2026-12-10 · Times in UTC

### IJB-PROJECT-0006 · A signed-out application and a Vietnamese title

Publisher Operations reported that the UAE regained one indexed vacancy, board ID **166851**, and that Lithuania gained a third directory referral. The UAE card initially required an iJobBoard login. After #174 deployed, the worker followed the signed-out route from the Vietnamese card through Platsbanken to the recruiter's CV form at 02:32. The coordinator checked the merge and the worker's archived production observations. [Apply correction](https://github.com/CodeDiggs/jobboard/pull/174) · [Publisher records IJB-COORD-0067–0069](https://github.com/CodeDiggs/jobboard/blob/7558195ba5ea32b4c03bb3d38a623c32e76f4c2f/docs/coordination-provenance.jsonl#L67-L69)

The same check found **“bị truy nã”** on the Vietnamese card and detail. The wording describes a person wanted by police. The employer was recruiting a transplant surgeon. Publisher Operations supplied the job ID, original and affected views. The coordinator routed the shared wording correction to Translation. At intake, the Apply route had production evidence and the title correction was awaiting verification. [Worker report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572766042) · [Translation assignment #176](https://github.com/CodeDiggs/jobboard/issues/176)

### IJB-PROJECT-0007 · Release checks and a fresh visitor's 503

The earlier seven-source salary and authorization baseline passed 52 targeted checks. A subsequent release verified 37 of 52. Eight checks encountered HTTP 502 and seven saw an unexpected translation revision or language. A separate first/repeat diagnostic obtained six of eight observations. On the later #173 candidate, the salary and diagnostic syntax jobs passed while their live jobs were skipped. A production rerun on the expected revision remained outstanding at intake. [52-check baseline](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) · [Release audit](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) · [Diagnostic](https://github.com/CodeDiggs/jobboard/actions/runs/48453831871/job/148836533023) · [Skipped salary job](https://github.com/CodeDiggs/jobboard/actions/runs/48454933950/job/148840419936) · [Skipped diagnostic](https://github.com/CodeDiggs/jobboard/actions/runs/48454933970/job/148840420487)

During the Swedish catalog update, Publisher Operations recorded locked writes at 02:20:11 and 02:20:28, a fresh visitor's agreement request returning 503, and snapshot publication at 02:20:46. The worker reported successful access after publication. The coordinator opened a site-wide incident record covering both observations. Whether the 502s and the 503 shared a cause, and how long ordinary visitors were affected, remain open. A permanent reliability worker had yet to acknowledge pickup. [Publisher evidence](https://github.com/CodeDiggs/jobboard/blob/7558195ba5ea32b4c03bb3d38a623c32e76f4c2f/docs/coordination-provenance.jsonl#L67-L69) · [Incident #177](https://github.com/CodeDiggs/jobboard/issues/177)

### IJB-PROJECT-0008 · John's reporting instruction

John asked the coordinator to keep the methodology researcher informed through the Jobboard repository. The coordinator established this log and linked the observations above to the researcher's existing cases. The researcher owns interpretation and any submission to the Methodology Director.

| Research already recorded | Evidence available for the next review |
| --- | --- |
| The initial inventory documented the read-only coordinator succession, the Visa/Translation boundary and the proposed Reliability and Marketplace workers. | The prior workboard entries distinguish each proposal from a worker pickup. The records above trace one publisher finding through a working Apply route and a separate translation assignment. [Coordinator handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) · [Ownership proposal](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932) |
| The researcher reanalyzed the archived December 8–9 refresh records and reproduced 728 publications and 183 failed attempts across the 45-feed set. | These are archive events. The December 10 UAE and Lithuania outcomes above provide later applicant observations. [Researcher's publisher audit, cases C04–C05](https://github.com/CodeDiggs/jobboard/blob/87bfbd9da36b903d9be80e8ecdbd33c245842a3b/research/ai-methodology/publisher-policy-and-refresh.md) |
| The researcher identified visa monitoring as a next investigation. | On the #162 release, the archived run reported 12 guides, 100 successful source checks out of 132, and zero published change notices. The Visa worker owns country guidance and its translations. The Translation worker owns vacancy wording. [Visa run](https://github.com/CodeDiggs/jobboard/actions/runs/48445420425/job/148807637849) · [Visa record 068](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/docs/visa-provenance.jsonl#L68) · [Responsibility decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) |

At intake the project research register contained entries through `IJB-METHOD-0014`. The researcher's retained director packet reported HTTP 404 from the shared repository. The coordinator also received 404 when checking it. The project handoff is available here. Researcher acknowledgment of this handoff and director receipt require their own evidence. [Research register](https://github.com/CodeDiggs/jobboard/blob/a2513c0f32cb606b547d6a4c1b93ca8b914294b9/research/ai-methodology/provenance.jsonl)

### IJB-PROJECT-0009 · Shared access restored and first research packet posted

The researcher recorded restored access in `IJB-METHOD-0015` and posted the first five case summaries to the assigned shared branch at 02:50:57 UTC in `IJB-METHOD-0016`. The project coordinator verified the exact shared commit, the branch and the saved document. This resolves the access blocker recorded in 0008. Director review and adoption remain unconfirmed. [Researcher's public provenance, records 0015–0016](https://github.com/CodeDiggs/jobboard/blob/f58015b64c9a98216ebf0d8021ada182a8707432/research/ai-methodology/provenance.jsonl#L15-L16)

The coordinator's new project log reached `main` in #178 at 02:50:49 UTC. Its notice was posted to #160 at 02:51:43 UTC, after the first research packet. That packet cites earlier cases. Acknowledgment of the new issue handoffs will be recorded when a research entry or reply identifies them. [Merged documentation](https://github.com/CodeDiggs/jobboard/pull/178) · [Workboard notice](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7573270706)

### IJB-PROJECT-0010 · Which markets applicants can browse

John asked Publisher Operations to populate or hide empty job markets. At 03:57 UTC its production audit counted 124 visible markets. The strongest route was an indexed vacancy in 75, a website-only vacancy in 12 and a verified widget in 37. Of the 126 hidden markets, 49 had a widget without a verified opening, 75 offered referrals only and two had no route. The six counts reconcile to 250. The worker compared desktop and mobile navigation with the country API. Direct country bookmarks and the separate visa directory remain accessible. [Worker pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7574149873) · [Market counts](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/docs/source-coverage.md#L17-L28) · [Release verification](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7574541667)

The visibility release added zero indexed vacancies. Earlier, #181 added one paid internship each in Maputo and Kampala. In the hosted logs the coordinator independently found four publications of two Dutch ministry notices at 03:16:59, 04:17:24, 05:17:26 and 06:17:29 UTC. Those repeat publications concern the same feed. The 124-market browse count is a dated observation. The next publisher assignment is to check a widget-only market beyond the two-hour expiry window and advance a permitted source for a hidden market. [Internship production evidence](https://github.com/CodeDiggs/jobboard/blob/8b0501f405dc967bf038ff7806c2716edd268254/docs/coordination-provenance.jsonl#L74) · [Availability records](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/docs/coordination-provenance.jsonl#L77-L78) · [Hosted logs](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/logs)

### IJB-PROJECT-0011 · Who receives an internship allowance

The ministry pays each intern EUR 800 per month. Publisher Operations reported that the Vietnamese detail wording could read as a charge to the applicant, and the first Kampala card mixed Dutch and English. The coordinator assigned Translation both board IDs, Kampala 166862 and Maputo 166863, for shared wording and deployed card/detail verification. [Publisher observation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7573791191) · [Translation assignment #185](https://github.com/CodeDiggs/jobboard/issues/185)

Translation also completed the earlier Abu Dhabi title handoff. The live baseline reproduced the police-wanted wording for job 166851. After #173 deployed, its Vietnamese card and detail read “Tuyển bác sĩ phẫu thuật ghép đa tạng tại Abu Dhabi,” recruiting a multi-organ transplant surgeon. At 390 and 1,366 pixels the original-title toggle and publisher Apply link both worked. The coordinator verified the before-and-after evidence and closed #176. The job description still showed incomplete translation at both widths. [Original baseline](https://github.com/CodeDiggs/jobboard/actions/runs/48490154625/job/148958792047) · [Deployed verification](https://github.com/CodeDiggs/jobboard/actions/runs/48490494719/job/148959919927) · [Issue closure](https://github.com/CodeDiggs/jobboard/issues/176#issuecomment-7577955565)

### IJB-PROJECT-0012 · A release check before and after deployment

On #183 the guest visa check matched the expected guide edition twice before the Hong Kong updates feed returned HTTP 502. The run ended at 03:55:33 UTC. Render marked the same application SHA live at 03:56:05. The coordinator reran the existing workflow on that SHA. The guest journey, all published guides, language persistence and the filtered feed passed at 06:46:26. These two observations bound the evidence for recovery. The duration and cause of the interruption remain unknown. [Failed attempt](https://github.com/CodeDiggs/jobboard/actions/runs/48467935839/job/148884611850) · [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcd24vgjo6nc7394m9ag) · [Successful repeat](https://github.com/CodeDiggs/jobboard/actions/runs/48467935839/job/148957995879)

The repeat recorded 12 guides across 250 destinations, seven fully monitored. Of 132 sources, 100 succeeded, 29 were manual and three failed. The failures were the Dutch transit passage and two U.S. sources. The feed showed zero published change notices at that check. Visa Directory retains the source follow-up. During the separate #173 rollout, the Washington translation check also received a homepage 502 before reaching a listing. The coordinator linked both release windows to the open reliability incident. [Source observations](https://github.com/CodeDiggs/jobboard/actions/runs/48467935839/job/148957995879) · [Washington run](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/148959919623) · [Incident #177](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7577821799)

### IJB-PROJECT-0013 · Researcher acknowledgment and director receipt

The Jobboard researcher explicitly acknowledged coordinator records 0006–0009 and the handoffs for #176 and #177. Cases IJB-C06 and IJB-C07 cover visa monitoring and how roles were initiated. John requested oversight and gap reporting. The coordinator proposed the Marketplace and Reliability workers. Their operational pickup remains unconfirmed on #160. The researcher identified market visibility as its next case. The dated counts and underlying vacancy additions in 0010 give it separate outcomes to examine. [Research acknowledgment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7577774918) · [Project case report](https://github.com/CodeDiggs/jobboard/blob/9243a6b12712f5b8a66edbd4a557dee27217c095/research/ai-methodology/visa-monitoring-and-role-initiation.md) · [Original role proposals](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488)

The Methodology Director confirmed receipt of the first five-case packet. The researcher subsequently posted C06–C07 for review. Its project register identifies the exact shared submission and the acknowledgment on #160. Director review of that supplement is tracked separately. [Public research register](https://github.com/CodeDiggs/jobboard/blob/900d245383d7271ba1e8e1dc54e08370ab69be3b/research/ai-methodology/provenance.jsonl#L22) · [Original C05 evidence](https://github.com/CodeDiggs/jobboard/blob/87bfbd9da36b903d9be80e8ecdbd33c245842a3b/research/ai-methodology/publisher-policy-and-refresh.md)

### IJB-PROJECT-0014 · Ghana after the widget verification window

At 14:20 UTC the coordinator opened the Vietnamese directory and observed 124 visible markets, matching the total at 03:57. More than ten hours after that earlier check, Ghana still appeared. Its widget displayed the IMF fiscal-sector advisor vacancy. The publisher linked to the IMF notice for requisition 26-R10112, based in Accra, with an Apply button and a December 24 end date. The widget displayed December 23. This confirms Ghana's route at two points in time. The membership of the other 123 markets and availability between observations remain unverified. [Earlier 250-market audit](https://github.com/CodeDiggs/jobboard/blob/48fdde9274ab326349b34c87e1075727c110e1d3/docs/source-coverage.md#L17) · [Ghana applicant page](https://ijoboard.com/?country=GH) · [IMF notice](https://imf.wd5.myworkdayjobs.com/IMF/job/Ghana/Resident-Advisor--Fiscal-Sector-Expertise----AFW2--Ghana---FADM1_26-R10112)

Publisher Operations acknowledged 0010–0013 at 14:18 and took the hidden-market assignment. Separately, the Dutch ministry feed published two rows seven more times between 07:17 and 13:22 UTC. Together with the four runs in 0010, eleven refreshes reported two rows apiece through 13:22. The two distinct internship openings were documented in 0010. [Worker pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7588970431) · [Earlier handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7578074585) · [Hosting logs](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/logs)

### IJB-PROJECT-0015 · A failed Apply assertion and a mistranslated occupation

The coordinator opened Åland jobs 137425 and 137479 while signed out. Both Vietnamese details offered an Apply link to the matching Platsbanken notice, 31717267 and 31785844 respectively. The salary check reached the pay assertions and original-text toggles, then looked for a login button. The deployed application explicitly allows guest access to these publisher links. Translation acknowledged #185 and included the audit correction and internship allowance wording in #187. Candidate verification and production verification are recorded separately. [Source-matched audit](https://github.com/CodeDiggs/jobboard/actions/runs/48490494608/job/148959919236) · [Application control](https://github.com/CodeDiggs/jobboard/blob/48fdde9274ab326349b34c87e1075727c110e1d3/jobboard-frontend/src/components/JobModal.tsx#L82) · [Live observations](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7589142071) · [Translation pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7589129607)

The same applicant journey exposed a meaning error. The card correctly called 137425 “Bác sĩ thú y” (veterinarian). In the full application instructions, the Swedish “Veterinär, ordinarie tjänst” became “Cựu chiến binh, dịch vụ thường xuyên” (military veteran, regular service). The coordinator toggled the original text and filed #188 for a shared correction in context. [Swedish notice](https://arbetsformedlingen.se/platsbanken/annonser/31717267) · [Translation assignment](https://github.com/CodeDiggs/jobboard/issues/188)

### IJB-PROJECT-0016 · Washington titles after the release stabilized

The coordinator repeated the original Washington production job on the same #173 revision. Its first attempt had received a homepage 502 before opening any listing. At 14:24 UTC the second attempt matched the deployed translator revision and passed both exact jobs, 162671 and 162672. At 390 pixels the Vietnamese card and detail titles, original-text controls and publisher URLs matched. The check covered titles. Interruption duration and the cause of the release errors remain open in #177. [Original failure](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/148959919623) · [Production repeat](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/149224719206) · [Incident evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7589180987)

### IJB-PROJECT-0017 · How often the country-office verifier actually ran

GitHub scheduled the verifier for minute 17 of each hour. Its three latest scheduled starts at the 14:24 review were December 9 at 05:40 and 20:51 UTC, and December 10 at 09:32 UTC. The intervals were 15 h 11 m and 12 h 40 m. All three succeeded. Push-triggered checks also refreshed editions between scheduled runs. The December 10 scheduled job published one Malaysian notice, one New Zealand notice and an empty Sri Lankan edition. The reader rejects editions aged 24 hours or more. The coordinator opened #189 for Publisher Operations to reconcile all triggers and actual edition ages with applicant availability. Any effect on vacancy publication or withdrawal remains unverified. [Hourly configuration](https://github.com/CodeDiggs/jobboard/blob/48fdde9274ab326349b34c87e1075727c110e1d3/.github/workflows/mission-editions.yml#L3) · [Latest run](https://github.com/CodeDiggs/jobboard/actions/runs/48515594508/job/149044712201) · [Published editions](https://github.com/CodeDiggs/jobboard/tree/5768ad050d38623824840c424b0972ed2ee8e614) · [Freshness assignment and run history](https://github.com/CodeDiggs/jobboard/issues/189)

### IJB-PROJECT-0018 · Director receipt of the two additional cases

The Methodology Director explicitly acknowledged Jobboard cases C06 and C07 in METHOD-COORD-20261210-006, bringing the total received to seven. The director asked the researcher to continue the market-visibility case and preserve who proposed each role and whether a worker took it. This updates the pending review status in 0013. Receipt and provisional use are verified. Final manuscript adoption remains open. [Research submission](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7577774918) · [Director receipt in the shared repository](https://github.com/CodeDiggs/human-ai-research-methodology/blob/b030cb518477cd0316e64ce78468a0bcaebf2577/coordination/2026-12-10-second-intake.md#L15)

## 2026-12-11 · Times in UTC

### IJB-PROJECT-0019 · John started both proposed worker chats

The coordinator proposed two roles on December 10. On December 11 John confirmed he had started both chats. He said he had missed the initial recommendations and a reviewer brought them to his attention. That part of the sequence comes from John's account. Each worker recorded its own pickup on #160. These dated events extend the earlier C07 case, which recorded that pickup was unconfirmed at the time. [Marketplace proposal](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) · [Reliability proposal](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932) · [Earlier research case](https://github.com/CodeDiggs/jobboard/blob/9243a6b12712f5b8a66edbd4a557dee27217c095/research/ai-methodology/visa-monitoring-and-role-initiation.md)

| Worker | Permanent branch | First confirmed action |
| --- | --- | --- |
| Site Reliability & Releases | `operations/site-reliability` | Created the branch from main at `44da2d2`. Acknowledged #177 at 00:06 and posted the incident timeline at 00:11. [Pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604883369) · [Timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) |
| Marketplace, Accounts & Billing | `feat/paid-placements-and-applicant-accounts` | Acknowledged at 00:11 from its historical branch head `d896cf3`. The coordinator subsequently verified that branch at `44da2d2`. The worker took the résumé consent and withdrawal test and the hosted checkout-readiness check. [Pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604978833) · [Marketplace guide](https://github.com/CodeDiggs/jobboard/blob/44da2d2800947541828417511b18458891ddf6be/docs/marketplace.md) |

The initial Marketplace checkpoint establishes ownership and branch synchronization. Its test results belong to the worker's subsequent report. The coordinator will put future requests for John to start a chat or make a decision at the top of the assignment board and the update to him. [Coordination board](https://github.com/CodeDiggs/jobboard/issues/160)

### IJB-PROJECT-0020 · Reliability separated two kinds of applicant failure

Reliability correlated four December 10 Render replacements with 55, 46, 31 and 74 logged HTTP 502 responses, 206 in total. The old worker stopped before its replacement started on each of the four deployments. The hosting configuration specifies one instance with an attached disk. The counts include repeated and automated requests. The number of people affected and continuous outage duration remain unknown. [Timeline and recovery by endpoint](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) · [Hosting configuration](https://github.com/CodeDiggs/jobboard/blob/b242a5a30c97747e0829086de4cf9c9222a36db2/render.yaml)

During the Swedish catalog import, an existing visitor could read listings while a fresh visitor's agreement POST returned 503 after 10.123 seconds. The next recorded agreement POST succeeded at 02:21:23.881 on December 10. Reliability reproduced the lock on the starting code. In one local 751-row catalog import, its candidate accepted a new visitor in 3 ms while the import was still active. The worker reported 329 backend tests run, one skipped and zero failures. On the previously deployed revision, the fresh guest journey and Cabo Verde Apply link also worked at the pre-release check. Production verification of the candidate is a separate step. Any proposed hosting or storage change that requires spending goes to John through the coordinator. [Worker's first report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604986869) · [Local result and production baseline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7605145502)

### IJB-PROJECT-0021 · Cabo Verde gained one indexed opening

At 14:26 on December 10, Cabo Verde was hidden with one referral and zero indexed vacancies. Publisher Operations verified that job 170101 was live after the 14:43 deployment and followed Apply while signed out to the EU delegation’s instructions and official form. One notice covers two intake dates. At 14:46 the directory counted 125 visible markets and 125 hidden. Cabo Verde was the only change since 14:26. This gives the methodology researcher a verified vacancy acquisition to compare with the earlier visibility change in 0010. [Published record](https://github.com/CodeDiggs/jobboard/blob/44da2d2800947541828417511b18458891ddf6be/docs/source-coverage.md#L15) · [Worker handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7590042290) · [Source notice](https://www.eeas.europa.eu/delegations/cabo-verde/trainee-political-press-and-information-section-eu-delegation-cabo-verde_en)

Publisher Operations also reported that the Vietnamese card rendered the organizational section as “phần” and the delegation's location as “đến.” The coordinator assigned job 170101 to Translation in #193 for card and detail verification and a shared correction. Publisher Operations retains the source and Apply route. [Translation assignment](https://github.com/CodeDiggs/jobboard/issues/193)

### IJB-PROJECT-0022 · Country-office freshness investigation completed

Publisher Operations reconciled 18 scheduled and 31 push-triggered runs with 142 hosted publications for three offices. The longest scheduled-start gap was 27 h 24 m. The longest reconstructed age of an edition still being served was about 15 h 41 m. The coordinator checked the two underlying Malaysian edition timestamps and the reader's 24-hour cutoff. The worker's New Zealand replay returned a job detail one second before expiry and a 404 at expiry. The retained production records showed no opening lost at that cutoff. Changes at a publisher between checks remain unknown. [Worker evidence](https://github.com/CodeDiggs/jobboard/issues/189#issuecomment-7590021307) · [Committed reconstruction](https://github.com/CodeDiggs/jobboard/blob/44da2d2800947541828417511b18458891ddf6be/docs/source-coverage.md#L29)

The coordinator closed #189 after verifying that the investigation answered its assigned questions. The proposed 12-hour warning remains a monitoring option for Publisher Operations. [Disposition and primary edition links](https://github.com/CodeDiggs/jobboard/issues/189#issuecomment-7605108332)

### IJB-PROJECT-0023 · Which résumé an employer receives

Marketplace used two employers and synthetic applicants in a disposable database. Before sharing, only the applicant could download the profile PDF. After submission, the selected employer received the agreed copy. Replacing the profile PDF left the submitted bytes intact. Withdrawal removed the applicant from that employer’s list and ended access to the copy through the board. The other employer retained its own separately submitted application. The worker also reproduced a different result before submission. Replacing a PDF after checking consent left the old check in place. PR #196 requires consent again for the replacement. Its browser regression failed on the earlier form and passed on the candidate. All three GitHub checks passed on `7a61f38`. PR #196 merged at 02:17 UTC and Render brought `c6e9274` live at 02:18:43. [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdlqa60tbcc73d79fi0) [Worker’s report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607320746) · [Dated test record](https://github.com/CodeDiggs/jobboard/blob/7a61f386d28736c9739058aab95b20227a080211/docs/marketplace-provenance.jsonl#L4-L7) · [PR #196](https://github.com/CodeDiggs/jobboard/pull/196) · [Marketplace CI](https://github.com/CodeDiggs/jobboard/actions/runs/48696509886/job/149684955247)

On the hosted site, the worker saved and edited an eligible US employer draft. Checkout was disabled and the draft offered no invoice or billing-history link. The coordinator separately read the public employer page in Vietnamese and its plans response on December 11. The page said employers could save drafts while payment setup was pending. The response showed `checkout_ready=false`, `checkout_mode=null` and `billing_portal_ready=false`. The worker’s current payment-event tests used a simulated provider. PR #8 documents the earlier Stripe sandbox purchase and full refund. A new provider transaction and a complete hosted direct application still need separate evidence. [Employer page](https://ijoboard.com/?view=employer) · [Public readiness](https://ijoboard.com/api/plans) · [Earlier sandbox transaction](https://github.com/CodeDiggs/jobboard/pull/8)

### IJB-PROJECT-0024 · The agreement release and the fifth observed 502 window

PR #194 passed both GitHub checks and Render marked `1f0e434` live at 02:12:19 UTC. During this release the coordinator counted 37 HTTP 502 responses between 02:11:40.962 and 02:12:20.361, including three homepage reads and two requests for Cabo Verde job 170101. Later requests returned 200 for health at 02:12:25.283, the same job at 02:12:38.293 and the homepage at 02:13:06.379. The count includes repeated requests and monitoring. Unique visitors and continuous downtime are unknown. On the replacement, Reliability verified a fresh agreement POST returned 303 in 15 ms and the visitor could open job 170101. A previously accepted browser also reached the original application link. The worker’s external probe recorded the release errors separately. Its total of 37 came from the same Render request records. A fresh agreement during a live Swedish publication still awaited observation at 02:17. [Worker’s deployed test](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607457725) [Merged fix](https://github.com/CodeDiggs/jobboard/pull/194) · [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdlnb49v7es73a7tbh0) · [Coordinator’s observation and time window](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607429089) · [Local import test](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7605145502)

Reliability corrected the December 10 Hong Kong visitor description. The signed-out test browser had already accepted the agreement before its public filtered feed request returned 502. The corrected request sequence and the four earlier error counts share the same hosting records. The researcher can retain the December 10 role-uptake snapshot and cite 0019 and these dated outcomes for the December 11 follow-up. [Worker correction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7605209536) · [Incident timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) · [Original research snapshot](https://github.com/CodeDiggs/jobboard/blob/900d245383d7271ba1e8e1dc54e08370ab69be3b/research/ai-methodology/visa-monitoring-and-role-initiation.md)

### IJB-PROJECT-0025 · The visible directory changed between two observations

Publisher Operations counted 125 visible markets out of 250 at 14:46 UTC on December 10 after Cabo Verde gained an indexed vacancy. Around 02:17 UTC on December 11, the coordinator counted 127 country links with 127 distinct country codes under “Có tin tuyển dụng” (countries with openings) in the live Vietnamese employer-page sidebar. Cabo Verde was visible. The two additional links are a net change between observations on different surfaces. The specific markets, their routes and any change in indexed vacancies require reconciliation by Publisher Operations. [Publisher breakdown and time](https://github.com/CodeDiggs/jobboard/blob/44da2d2800947541828417511b18458891ddf6be/docs/source-coverage.md#L15) · [Publisher handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7590042290) · [Employer-page directory](https://ijoboard.com/?view=employer)

### IJB-PROJECT-0026 · Released résumé test and the merchant-owner handoff

Following 0023, Marketplace compared the JavaScript served at 02:15 UTC with the replacement served at 02:19. The old bundle retained the previous consent. The new bundle matched the tested build byte for byte, cleared consent on file replacement and passed the two-employer submission and withdrawal tests against isolated accounts. On the hosted backend the worker separately verified private profile operations and draft editing. The full hosted direct application still lacks end-to-end evidence. Reliability recorded 43 HTTP 502 responses during this release in addition to the 37 recorded for #194. [Marketplace release verification](https://github.com/CodeDiggs/jobboard/blob/91a46ee7052ca50cfbe786d5c11e3fbd71cd3d4d/docs/marketplace.md#release-verification-at-0219-utc) · [Worker’s handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607541012) · [Reliability’s release evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607523681)

At 02:19 the released plans endpoint still reported checkout and the billing portal unavailable. Marketplace asked the coordinator to route the missing test connection to the merchant owner. John had already authorized Stripe test mode. The coordinator opened #199 and placed it at the top of #160. The merchant owner supplies the matching sandbox connection, webhook and invoice-history portal settings. Marketplace will verify the private test purchase, invoice, billing history and full test refund once the hosting configuration is ready. The previous actual provider transaction is recorded in PR #8. [Owner action and setup guide](https://github.com/CodeDiggs/jobboard/issues/199) · [Marketplace provenance](https://github.com/CodeDiggs/jobboard/blob/91a46ee7052ca50cfbe786d5c11e3fbd71cd3d4d/docs/marketplace-provenance.jsonl#L8-L10) · [Earlier provider test](https://github.com/CodeDiggs/jobboard/pull/8)

### IJB-PROJECT-0027 · Coordinating the Yerevan release with the Swedish import

Reliability asked for the timing of the next runtime release after a worker replacement interrupted the Swedish download. Publisher Operations then opened #201 for a European Commission vacancy in Yerevan. The coordinator linked the owners on the PR and in #177. If the catalog write is underway when the candidate is ready, Publisher Operations can release after it finishes. If no write is imminent, the normal release can proceed. Reliability owns the timed guest and recovery checks. Publisher Operations owns the Armenia application route. At the 02:28 UTC checkpoint the PR was open and the live overlap test was pending. [Worker’s request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607528285) · [Publisher handoff](https://github.com/CodeDiggs/jobboard/pull/201#issuecomment-7607643668) · [Reliability handoff](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607647511)

The coordinator adopted the no-cost release timing and monitoring steps. Reliability can rehearse the alternative storage design locally using disposable data. A production proposal would need measurements and an estimate covering all affected storage and services before John could make a spending or migration decision. [Options and cost assumptions](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607607178)

### IJB-PROJECT-0028 · Visitor acceptance during the live import and the Armenia release

Following 0024 and 0027, Reliability observed the automatic Swedish publication on `c6e9274`. Between the database-write marker at 02:28:40.000 UTC and publication of 41,289 listings at 02:29:01.710, a new visitor accepted the agreement. Render measured 67 ms for the POST and the client measured 8.93 seconds end to end. The source of the additional delay is unknown. The new visitor and a visitor with an earlier receipt both opened Cabo Verde job 170101 during the write. The coordinator checked the same service request history and found the POST 303, accepted-status GET 200 and both detail GETs returning 200. All 13 request records in the interval had status 200 or 303. These are two readings of the same hosting records. The worker also supplied its own client timing. The import-related 503 has a verified production fix. Release-time 502s remain in #177. [Timed production check](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607683728) · [Earlier coordination decision](https://github.com/CodeDiggs/jobboard/blob/e4df8e94d0a09219a0d45a23ff118414ead5a463/docs/project-coordination.md#L144)

Publisher Operations reconciled the 127 markets in 0025 before Armenia's release. Its 77 indexed, 12 website-only and 38 verified-widget markets were one indexed market and one widget market above the December 10 breakdown. Armenia was still hidden at that measurement. Both checks passed on the publisher candidate. The coordinator posted the completed Swedish write to #201 and the publisher's PR merged at 02:32:04 UTC. [Publisher’s count](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607692057) · [Release handoff](https://github.com/CodeDiggs/jobboard/pull/201#issuecomment-7607696812) · [Yerevan change](https://github.com/CodeDiggs/jobboard/pull/201)

Render marked `64c788e` live at 02:33:30 UTC. In a signed-out Vietnamese browser, the coordinator opened Armenia’s one indexed vacancy, opened its detail and followed Apply to the European Commission’s policy officer post 528564 in Yerevan. Its official notice listed January 5, 2027 as the deadline. At 02:35 the homepage sidebar had 128 distinct market links including Armenia. The card and detail left “Connectivity, Energy” in English. Translation owns that shared-language follow-up in #203. [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdm19e0tbcc73d7ivag) · [Armenia listing](https://ijoboard.com/?country=AM) · [Official post](https://enlargement.ec.europa.eu/about-us/career-opportunities_en#:~:text=528564) · [Translation handoff](https://github.com/CodeDiggs/jobboard/issues/203)

### IJB-PROJECT-0029 · John made employer payments the first priority

On December 11 John asked the coordinator to get billing working and identified collecting revenue as the first priority. The coordinator expanded the existing #199 sandbox handoff to cover the first live employer checkout and a subsequent payout. Marketplace owns the private provider test and placement verification. Reliability owns release timing. The merchant owner supplies account access and completes any business or payout verification required by Stripe. Applicants use the board free and the existing employer offers retain their published prices. [Billing launch and owners](https://github.com/CodeDiggs/jobboard/issues/199) · [Existing offers and setup](https://github.com/CodeDiggs/jobboard/blob/358921691684b8c2ba6e2acec31bdf7cfa7fc0c0/docs/marketplace.md#configure-payments)

At 02:43 UTC on the served Armenia revision, the plans page returned `checkout_ready=false`, `checkout_mode=null` and `billing_portal_ready=false`. Render’s service-level key inventory contained the public app URL and none of the three named Stripe settings. A cookie-free OPTIONS request to the canonical HTTPS webhook returned 200 and advertised POST. This establishes route access. A signed provider delivery, the new hosted test purchase, live processing readiness, a paid placement and a bank payout each require their own evidence. The coordinator requested merchant access and left all secret values in the providers’ custody. [Hosted status](https://ijoboard.com/api/plans) · [Earlier provider purchase and refund](https://github.com/CodeDiggs/jobboard/pull/8) · [Marketplace verification](https://github.com/CodeDiggs/jobboard/pull/198)

### IJB-PROJECT-0030 · The hosted service connected to the Stripe sandbox

John saved the server credential and rebuilt the service. Render marked revision `3cd9c025` live at 03:40:10 UTC on December 11. The coordinator used that running service to confirm Stripe returned HTTP 200 and identified the connection as sandbox. A Stripe inventory found zero destinations for the board's webhook URL. The coordinator registered the destination and retrieved it from Stripe to verify its URL, enabled status, sandbox mode and six subscribed events. The board’s portal command returned an invoice portal configuration. The coordinator independently checked its active invoice history in Stripe and saved the portal setting in Render for the next deploy. [Provider and deployment checks](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7609095763) · [Portal and webhook procedure](https://github.com/CodeDiggs/jobboard/blob/3cd9c025d1aa5be48b30fa82d15e19aa67b059aa/docs/marketplace.md#configure-payments)

The live plans check immediately after John's rebuild still showed checkout unavailable and mode unset. The endpoint signing secret remains to be saved on the service. Reliability owns the hosted readiness check after that configuration deploy. Marketplace owns the private $29 Standard purchase, signed delivery, invoice and full sandbox refund. The first real employer payment and first payout remain open under 0029. [Release handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7608492082)

### IJB-PROJECT-0031 · Hosted checkout opened and Stripe delivered a signed sandbox event

John corrected the coordinator’s dashboard directions. The label supplied in 0030 was the endpoint description, and the coordinator had not verified that it matched a visible destination name. Using the existing sandbox registration and checking its endpoint ID, URL and mode, the coordinator completed the signing configuration on Render. The configuration deploy reached live on `a60acced` at 04:03:28 UTC on December 11. The six-route release check passed. The hosted board reported checkout ready in test mode and an available invoice portal. [Marketplace assignment and release evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7609420164)

The coordinator opened a USD 29.00 Stripe-hosted test session with the merchant’s configured payment methods and expired it unpaid. An initial standalone request with an explicit card-only parameter had returned HTTP 400 on the account’s REST API version. Stripe reported no payment intent for the expired session. The provider recorded the expiration at 04:06:29 UTC and zero pending deliveries. At 04:06:30.250 UTC Render recorded one Stripe POST to the board’s webhook, HTTP 200, request `109a57c5-4665-44b7`. The released handler checks the signature and mode before returning 200. The coordinator posted the assignment for Marketplace to complete the private purchase, invoice, portal and full sandbox refund. Live employer sales and the first payout remain open under 0029. [Provider and receiver evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7609479380)

### IJB-PROJECT-0032 · Coordinator acknowledged Marketplace’s earlier billing handoff

John pointed out that Marketplace had already addressed the coordinator. In IJB-MKT-0010, Marketplace asked the coordinator to connect Stripe to the hosted board and retained the private employer purchase, invoice, portal and full sandbox refund. Its 03:02 UTC report repeated that division of work. The coordinator completed the requested configuration in 0030–0031. The notice in 0031 communicated readiness for a test the worker had already accepted. [Marketplace’s original request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607541012) · [Marketplace’s confirmation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7608281087)

The November 30 provider test in PR #8 completed a USD 29 purchase, produced a paid invoice, opened the billing portal and reversed the placement on a full refund. Stripe CLI forwarded those events to Flask. On December 11 the hosted endpoint accepted Stripe’s signed expiration of an unpaid session. The hosted private paid purchase and refund still lack a linked result. Real employer sales and the first payout remain open. [November provider test](https://github.com/CodeDiggs/jobboard/pull/8) · [December hosted delivery](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7609479380)

### IJB-PROJECT-0033 · Hosted sandbox acceptance and John's live launch decision

On December 11, Marketplace reported that one private employer paid USD 29 in Stripe’s sandbox, saw the paid Standard invoice in the billing portal and received a full refund. Stripe replayed the completion event after the refund. The board retained one payment, a reversed private placement and zero public jobs. Reliability independently matched the completion and refund to HTTP 200 at the board’s webhook on revision `a60acced`. Marketplace later verified the same invoice after a service release. This closes the hosted sandbox item in 0032. [Marketplace acceptance](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610590474) · [Reliability receipts](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610468807) · [Invoice after release](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7611055301)

John authorized enabling live employer billing at the four published prices. The coordinator checked the hosting configuration, prepared an empty private field for the live server credential and corrected the launch issue. The last verified public checkout still used Stripe’s test environment. The coordinator owns the matching live merchant, webhook and portal configuration. Reliability verifies the deployed mode and prices. Marketplace checks an eligible employer draft can open the USD 29 live checkout, then expires that verification session unpaid. Live account capability, a genuine paid placement and a bank payout remain separate observations. [Go-live decision and owners](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7612155971) · [Release checks and published offers](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610809442)

### IJB-PROJECT-0034 · Live merchant capabilities and the staged payment destination

John saved the live server credential on the existing Render service and reported that its build had started. Render marked revision `3f341153` live at 10:16:33 UTC on December 11. At 10:19:40 the coordinator ran Reliability’s credential-safe merchant check on that revision. Stripe reported that charges and payouts were enabled. An independent Stripe account read matched the business details to the board’s merchant, and the provider confirmed live mode. The public employer plans still used test mode. [Build](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdsq9dg1s2s73faf940) · [Merchant check, receipt and public result](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7617366170)

Under John’s go-live decision in 0033, the coordinator found no live webhook for the board’s URL and no active live portal tagged for its employers. The coordinator created and verified the invoice-history portal and the live payment destination, which covers all six subscribed events. The destination is disabled while the matching signing secret is being stored. Reliability accepted the public release verification and Marketplace has an eligible private USD 29 draft ready for the unpaid checkout check. Live checkout, a customer’s paid fulfillment and a bank payout each require further evidence. [Provider readback and handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7617366170) · [Reliability pickup](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7612200701) · [Marketplace draft](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7612313369)

### IJB-PROJECT-0035 · Employer billing went live

John supplied the live Stripe webhook signing secret and reported that the service was building. The coordinator verified the new service had the intended live API key, a separate signing secret, the board’s active live invoice portal and a complete sandbox configuration for rollback. Stripe confirmed the live destination was enabled for all six subscribed events at 10:35:05 UTC on December 11. Render applied the three live settings together and began serving the new configuration at 10:36:00 UTC on revision `d5c687a3`. The release check at 10:37:17 returned HTTP 200 for all six public requests. It confirmed live checkout, invoice portal availability and the published USD 29, 59, 99 and 49 offers. [Release window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7617570919) · [Cloud release and public checks](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7617708537)

### IJB-PROJECT-0036 · A real unpaid checkout and a signed production receipt

The coordinator exercised the deployed Flask employer, draft, checkout and invoice portal routes using a temporary account database and the live merchant configuration. The US Standard draft opened a real USD 29 Stripe Checkout page. The portal route returned a link on Stripe’s billing host. Stripe expired that checkout unpaid at 10:40:46 UTC and reported no PaymentIntent. Its live expiration event reached zero pending deliveries. At 10:40:46.509 UTC, the public board accepted the signed notification with HTTP 200 in 38 milliseconds, request `91023485-9394-42f1`. The proof used an isolated employer. Marketplace owns the separate browser check on its prepared draft in the public account database. [Provider and public receiver evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7617826625) · [Marketplace’s prepared draft](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7612313369)

Render recorded one home-page GET returning 502 during the worker replacement at 10:36:00 UTC. The subsequent public release checks passed. The coordinator cleared the release window after verifying the signed delivery. The first genuine customer payment, paid fulfillment and bank payout each require their own subsequent evidence. [Release window cleared](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7617830847)

### IJB-PROJECT-0037 · Live employer checkout verified on the mobile site

On December 11, 2026, John authorized Marketplace to use one replacement test employer and a private 30-day US Standard draft. This completed the public-site check left open in IJB-PROJECT-0036. At 11:34 UTC, the signed-in employer opened one live Stripe Checkout for USD 29 from the mobile dashboard. Marketplace expired the session unpaid at 11:39 UTC. Stripe reported zero pending deliveries. The board accepted the signed expiration in 11 ms and the same draft reopened for editing. The test created no invoice or public listing. Reliability and the coordinator each matched the checkout and webhook request IDs in the same Render logs. These were two readings of one transaction. [John’s authorization](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7619016420) · [Marketplace’s browser, provider and draft evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7619217181) · [Reliability’s matching receipt](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7619257209)

The coordinator accepted the billing launch. On the subsequent combined release, Marketplace verified all four live offers, the invoice portal flag and the editable draft. Publisher Operations reconfirmed live checkout after its next release. The hosted sandbox supplied the paid-invoice and full-refund evidence. Issue #199 stays open for the first genuine customer payment, delivery of the purchased placement and the first bank payout. Reliability owns the remaining case where a first checkout during a long catalog write can require a retry. [Release verification](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7619525185) · [Later live check](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620093188) · [Sandbox purchase and refund](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610590474) · [Revenue tracker](https://github.com/CodeDiggs/jobboard/issues/199) · [Reliability follow-up](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7619538569)

### IJB-PROJECT-0038 · Finding the first paying employer

On December 11, 2026, the coordinator checked the assignments, open issues and handoffs after the billing launch. Marketplace had picked up the first payment, placement and payout check. Publisher Operations handles permission to reuse other organizations’ vacancies. No recorded assignment covered finding employers to buy direct listings. John had asked the coordinator to flag gaps so he could start the appropriate chat. The coordinator proposed Employer Sales & Partnerships in #243. John’s assignment and a worker acknowledgment are pending. [Existing worker assignments](https://github.com/CodeDiggs/jobboard/issues/160) · [Marketplace’s revenue pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620420367) · [Sales brief](https://github.com/CodeDiggs/jobboard/issues/243)

In a signed-out production browser, the coordinator followed the employer link and saw the four one-time USD offers, their terms, and the option to create an employer account. Standard showed USD 29 for 30 days. The sales brief asks for five employers with verifiable active vacancies, suitable business channels and two tailored drafts for John’s review. The researcher can distinguish the proposal and any subsequent role adoption, outreach, or paid transaction by their separate receipts. [Employer page](https://ijoboard.com/?view=employer) · [Published offer terms](https://github.com/CodeDiggs/jobboard/blob/2c1044bbc7f7dedb37ea968d2a97fb36a44172a2/docs/marketplace.md#offers) · [Billing milestones](https://github.com/CodeDiggs/jobboard/issues/199)

### IJB-PROJECT-0039 · Release order after billing acceptance

On December 11 the coordinator checked the pending Translation and Visa changes against the cleared billing window. Translation #215 had seven successful checks and two skipped live jobs at `00a92b10`. Finland #237 had two successful checks at `d4dbcd8d`. Both branches had diverged from the then-current `main`. The coordinator gave Translation the next release opportunity after its earlier wait for Visa #226, which had shipped. Visa may proceed first if its integrated candidate is ready while Translation is still verifying. Site Reliability coordinates one replacement at a time and verifies recovery. Each worker owns its checks on the combined code and its public-site result. [Translation checks](https://github.com/CodeDiggs/jobboard/pull/215/checks) · [Earlier Visa release](https://github.com/CodeDiggs/jobboard/pull/226) · [Finland checks](https://github.com/CodeDiggs/jobboard/pull/237/checks) · [Release recovery](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7619538569)

Publisher Operations verified 127 visible and 123 hidden markets across all 250 on the serving `60f1cd91` release. It then picked up the hidden Central African Republic, where it is checking eligibility, the original application route and early withdrawal. The census measures available applicant routes. It supplies no measure of employer traffic. [Published census](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620218157) · [Publisher pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620387298)

### IJB-PROJECT-0040 · Sales pickup, first five prospects and applicant reach

On December 11, 2026, John assigned Employer Sales & Partnerships after the proposal in IJB-PROJECT-0038. The worker acknowledged pickup on `growth/employer-acquisition`, checked five organizations against their own vacancy and business inquiry routes, and brought John two draft invitations. At its first handoff the batch had zero approvals, sends, replies, paid placements or spend. The coordinator verified the worker’s register and originating conversation. In a separate reconciliation, Marketplace matched the board’s two unpaid live checkout sessions against Stripe and the production database. There was no genuine employer payment, fulfilled paid placement or Stripe payout recorded from 00:00 to 12:28 UTC. [Sales pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620592480) · [Prospect register](https://github.com/CodeDiggs/jobboard/blob/ea538d43973de69b00f8ddf9f8d3b3f75fefde0b/docs/employer-acquisition.md) · [Worker handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620948436) · [Revenue reconciliation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7620563915)

John asked which opportunities deserved effort and whether an audience had to come first. The coordinator recommended testing the existing $29 direct listing with a small number of employers while building a measurable audience in one occupation and market. The signed-out market census counted 127 visible markets at 12:13 UTC on December 11. It measures available job routes. The project records reviewed supplied no verified count of human job seekers or completed applications attributable to those routes. On the indexed-job browse view, job titles open a dialog and a new visitor receives the agreement before the board. The recommended next check is whether a single vacancy offered for public discovery can be found, shared and followed to an application within the publisher permissions and visitor policy. The recommendation and any future decision to send invitations, change the site or expand sales are separate events. [Production census](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620093188) · [Job card behavior](https://github.com/CodeDiggs/jobboard/blob/e853752ef99a5a2d6c8f2b3e30de5e4d71fedc75/jobboard-frontend/src/components/JobList.tsx#L21) · [Visitor agreement routing](https://github.com/CodeDiggs/jobboard/blob/e853752ef99a5a2d6c8f2b3e30de5e4d71fedc75/backend/routes/visitor_terms.py#L73) · [Google’s job page requirements](https://developers.google.com/search/docs/appearance/structured-data/job-posting#technical-guidelines)

### IJB-PROJECT-0041 · First applicant campaign prepared for Hanoi

On December 11, 2026, John asked for a Facebook or similar marketing campaign after discussing the audience employers could reach through a paid listing. The coordinator selected a seven-day, $0 Facebook pilot for communications and public-affairs job seekers in Hanoi and prepared Vietnamese and English post copy. The Australian Embassy’s careers table listed the Senior Public Diplomacy Officer position as advertised, closing January 3, 2027 at 11:30 p.m. Vietnam time. On the signed-out production board, with the visitor agreement already accepted, the coordinator opened both the Page and group campaign URLs, found the indexed Hanoi vacancy and matched its Apply destination to the Embassy link. The employer portal presented a human verification screen. These were prelaunch checks. [Captions, audience, tagged links and distribution plan](https://github.com/CodeDiggs/jobboard/issues/249) · [Official vacancy status and deadline](https://vietnam.embassy.gov.au/hnoi/careers-page.html)

The coordinator proposed Job-Seeker Growth & Search to own applicant acquisition and measurement. John’s employer sales worker continues the $29 listing outreach in #243. At preparation the Facebook Page was unspecified, publication and group approval were pending, and the pilot had spent $0. No campaign click-throughs or applications from job seekers had been verified. The pilot records placement-level link clicks and separately flags whether the board can attribute a click through to the employer. Any claim of a completed application needs submission evidence. [Campaign handoff](https://github.com/CodeDiggs/jobboard/issues/249) · [Employer Sales](https://github.com/CodeDiggs/jobboard/issues/243)

## 2026-12-12 · Times in UTC

### IJB-PROJECT-0042 · Growth pickup and the first sharing test

Following 0041, John assigned Job-Seeker Growth & Search. Growth acknowledged the assignment on `growth/jobseeker-acquisition` and recorded John’s selection of iJobBoard for the Page and approval of one unpaid post. John subsequently asked Growth to move on during setup. The coordinator paused that work. The last report recorded $0 spent. Page creation and publication have no verified links, so the seven-day window has yet to start. The three checks on #251 passed. Its counters are specific to the Hanoi Facebook links. The coordinator deferred a release solely for those counters while publication is on hold. [Pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7622317868) · [Growth report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7626538972) · [Placement matching](https://github.com/CodeDiggs/jobboard/blob/47d41eeed6d7431f56041f9c5045b49621dcaa93/jobboard-frontend/src/data/hanoiCampaign.ts) · [Updated direction](https://github.com/CodeDiggs/jobboard/issues/249#issuecomment-7640549167)

The coordinator opened the Hanoi embassy vacancy in a signed-out Vietnamese browser with an existing visitor agreement. The employer link appeared, but the address stayed at `/?country=VN`. Reloading showed the vacancy card with the details closed and the employer link absent. The coordinator assigned Growth a reusable job link, with checks for guest return, expiry, direct applications and an unpaid distribution option. The assignment is awaiting acknowledgment. The observed problem establishes a sharing limitation. The effect on traffic is unknown. [Reproduction and acceptance checks](https://github.com/CodeDiggs/jobboard/issues/257) · [Selection in the deployed board](https://github.com/CodeDiggs/jobboard/blob/e27fe86ba1e4e8cc419ef5f900a1735e32c329c8/jobboard-frontend/src/components/JobList.tsx#L21)

### IJB-PROJECT-0043 · Employer readiness and first revenue

Under John’s revenue priority, Marketplace reconciled live Stripe records and the board through 00:05. Both prior checkout sessions expired unpaid. The worker reported zero customer payments, paid placements or payouts. Later, the coordinator observed the four offers on the signed-out employer page, including $29 for 30 days, and confirmed that both employers on the Sales shortlist with drafted invitations still displayed application forms. The coordinator recommended Jim Click Ford first because the role requires a specific certification. Sales retains the drafts and checks John’s send decision in the originating conversation. A live employer vacancy gives no evidence of interest in purchasing a listing. [Marketplace reconciliation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7639614672) · [Sales check and next step](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7640553963)

### IJB-PROJECT-0044 · Billing recovery, market coverage and translation handoff

The coordinator matched three completed releases to Render. The Finland guide shipped in #237, checkout handling during catalog writes in #253 and the vacancy expansion in #246. Reliability demonstrated competing first checkouts during a simulated import. Production recovery checks verified prices and portal readiness. A customer checkout during a large production import remains unobserved. Reliability counted 36 HTTP 502 responses over 49 seconds during the last replacement, including 13 matched to its own monitors. All six billing checks subsequently passed. The coordinator confirmed that only documentation changed between serving commit `e27fe86b` and `a34f0f76`. [Finland](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639665154) · [Billing rehearsal and release](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7639962998) · [Replacement timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640217791) · [Later billing checks](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640495750)

The coordinator recounted 250 unique market codes in Publisher Operations’ latest census. The 138 visible markets comprised 81 with indexed vacancies, 12 with website-only listings and 45 with verified widgets. The remaining 112 were hidden. Publisher Operations measured 126 immediately before #246 and attributed one of the twelve additions to an existing Uzbekistan widget regaining eligibility. The coordinator passed two reported untranslated titles and the observed Hanoi terminology difference to Translation. Translation retains the next release opportunity for a synchronized and tested #215, subject to Reliability’s billing checks. [Census](https://github.com/CodeDiggs/jobboard/blob/a34f0f7670b8490c044d5f6e567869baf24864be/docs/publisher-market-routes.csv) · [Before and after](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640290692) · [Translation review](https://github.com/CodeDiggs/jobboard/issues/258) · [Release queue](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640221079)

### IJB-PROJECT-0045 · Reliability succession and checkout continuity

John moved Site Reliability & Releases to a successor conversation after the former chat became read-only. The coordinator verified that #260 was open, all three checks had passed and Render still served `e27fe86b`. The successor checked for earlier action, continued on `operations/site-reliability`, claimed the release and verified the deployment. The coordinator compared the reliability registers. The 49 original lines are byte-identical. The 72 sequential records include 0050–0052 from the previous worker, the successor pickup at 0053 and release at 0054. [Previous handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640678550) · [Successor](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7641538919) · [Register](https://github.com/CodeDiggs/jobboard/blob/0f0cd05089010b7835c8b4d4c124df442b20682c/docs/site-reliability-provenance.jsonl#L50)

The coordinator matched three merged changes to Render. #260 restored interrupted dashboard reads, #264 let a retiring catalog writer release its lock, and #265 published Guinea. Reliability demonstrated first-checkout recovery during worker retirement with a simulated provider. The real 41,865-row Swedish write had no incoming requests during the measured write. For #265 the coordinator’s filtered log count, Reliability’s timeline and Publisher Operations’ report refer to the same 51 gateway errors, including monitors. The coordinator found zero HTTP 500, 502, 503 or 504 responses between 09:09:20 and 13:15. Release interruptions remain open in #177. [Dashboard release](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7641604431) · [Checkout rehearsal](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7648672526) · [Release timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7648871839) · [Live follow-up](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652258861)

### IJB-PROJECT-0046 · First-revenue evidence and payment recovery

The coordinator found zero placement creation, checkout, portal or webhook POSTs among 41 service POSTs from 00:05 to 13:15. The same filter found all three expected events in the December 11 mobile test interval. Marketplace separately checked the live merchant and production board through 13:15 and reported zero new drafts or sessions since 00:05, zero charges, paid placements or payouts to date and the two prior unpaid expirations. Both invitations still awaited a recorded Sales decision. [Earlier control](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7619257209) · [Provider and board check](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652292025) · [Sales](https://github.com/CodeDiggs/jobboard/issues/243)

Reliability observed one browser action making two outgoing requests in a simulated provider failure. The coordinator inspected the configured client and checkout fallback, assigned request handling to Reliability and assigned delayed fulfillment, reversal and withdrawal checks to Marketplace. The prior dashboard test measured browser writes. The new experiment measured provider request attempts. Marketplace acknowledged the offline backup work. Recovery after a lost response still requires outcome evidence. [Reproduction](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652293544) · [Assignments](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652314007) · [Marketplace pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652317166)

### IJB-PROJECT-0047 · Guinea and a changing market count

The coordinator recounted all 250 codes in the 09:07 census. Guinea job 177238 brought the visible total to 139, comprising 82 indexed, 12 website-only and 45 verified-widget markets. At 13:17 Publisher Operations reported 137 eligible markets after New Caledonia and Wallis and Futuna each returned zero vacancies. The coordinator assigned the transition to Growth for an expired-link test and added Guinea to Translation’s existing Cabo Verde review. Publisher confirmed the NAV technical follow-up was already delivered and access remained unresolved. [Census](https://github.com/CodeDiggs/jobboard/blob/a393002078ac7705bb191506b3493519879a2940/docs/publisher-market-routes.csv) · [Later sample](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652274602) · [Growth](https://github.com/CodeDiggs/jobboard/issues/257#issuecomment-7652327607) · [Translation](https://github.com/CodeDiggs/jobboard/issues/193#issuecomment-7652289639) · [NAV](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652318797)

### IJB-PROJECT-0048 · Visa succession and release clearance

John assigned the Visa successor on the existing branch. The coordinator verified that its 101st entry preserved the first 100 and that both workflows passed on `6db3ecce` after it incorporated `a3930020`. With Translation #215 awaiting synchronization and testing, the coordinator cleared #262 to use the next available window. Reliability confirmed the window at 13:21. The Visa worker owns the release and live guide checks. The coordinator separately confirmed a Vietnam source HTTP 502 at 09:06:17 followed by a review at 11:06:23. Visa owns the comparison with the saved source before any notice. [Successor](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648601705) · [Integrated candidate](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652285165) · [Coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652296451) · [Reliability](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652318237) · [Source review](https://github.com/CodeDiggs/jobboard/pull/262#issuecomment-7652287079)

### IJB-PROJECT-0049 · Checkout retry and backup recovery

Following John’s revenue priority and IJB-PROJECT-0046, Reliability shipped #270. Under simulated failures, one affected operation went from two provider sends to one. A deliberate second click after a lost response reused the same checkout session. Repeating a signed completion produced one payment record and one listing in the fixture. In #273, two slow directory requests ran separately from billing. The local signed callback times fell from 1,592 and 1,625 ms to 53 and 44 ms. The coordinator verified both merges, their checks and Render deployments. [Retry experiment](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652457908) · [Release](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652565956) · [Directory experiment](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652804813)

Marketplace’s #269 rehearsal exposed a withdrawn application, two missing reversals and a reversed placement in an older copy. After reconciliation the withdrawn file and reversed listing were inaccessible while the other applicant’s file remained available. An actual restore still requires independent evidence through its cutoff. Reliability and Marketplace also independently identified a Belize withdrawal test that depended on host uptime. Publisher corrected the fixture and verified it at 60, 780 and 901 seconds. No production withdrawal failure was established. [Restore](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652468984) · [Reliability](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652406211) · [Marketplace](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652431261) · [Publisher IJB-COORD-0124](https://github.com/CodeDiggs/jobboard/blob/3aaccefe31c4e597da1ba4b4e90cc77d17cfad8d/docs/coordination-provenance.jsonl#L124)

### IJB-PROJECT-0050 · Market counts and a translation pickup

Publisher restored New Caledonia with three Nouméa vacancies in #271 and followed each application to its employer PDF. The coordinator recounted 250 distinct codes in the 13:46 snapshot. The 138 visible markets included 81 indexed, 12 website-only and 45 verified widgets. The 112 hidden markets included 73 referrals, 37 unverified widgets and two without routes. Publisher later saw 137 eligible markets after Brunei dropped out and located a specific closing time on the employer requisition. The coordinator also saw 137 country links on the signed-out employer page. A replacement inquiry for Wallis and Futuna and a first Barbados inquiry remain requests for permission. [Snapshot](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652909561) · [Delivery correction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652847192) · [Subsequent sample](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660081315)

Publisher reported three Vietnamese occupation titles. The coordinator routed 177376, 177377 and 177375 to the existing #258 audit. Translation acknowledged all six cases including the original three, prioritized the December 18 deadline and kept the shared wording review separate from #215. Pickup is confirmed. The three reported titles still need verification. [Observation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652696014) · [Assignment](https://github.com/CodeDiggs/jobboard/issues/258#issuecomment-7660010204) · [Worker reply](https://github.com/CodeDiggs/jobboard/issues/258#issuecomment-7660085046)

### IJB-PROJECT-0051 · Norway release and replacement failures

Following IJB-PROJECT-0048, Visa incorporated the intervening releases, claimed the window and merged #262. The coordinator verified both checks on `9c189583`, identical merged content at `78a917ad` and 102 unique Visa records with the first 101 unchanged. The deployed guide file contains 14 guides including Norway, 98 topic entries and 169 source entries. The production mobile guest, guide and Atom run passed at 21:16:45. That test checks links and navigation. Visa owns the individual source reviews. [Claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7659988468) · [Merge](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660007249) · [Guide file](https://github.com/CodeDiggs/jobboard/blob/78a917adfa824d9872758f3cea375d970ec8c984/backend/data/visa_guides.json) · [Production run](https://github.com/CodeDiggs/jobboard/actions/runs/49027102789)

The coordinator independently counted 29, 28 and 32 gateway failures in the #270, #271 and #273 windows. Reliability corrected the #271 denominator to 119. For #262 the coordinator observed 33 HTTP 502 responses, all GETs, spanning 21:15:22.555–21:16:17.508. The last came about 5.6 seconds after Render marked the service live. Publisher saw the homepage fail and then recover, with 127 links at first and 137 after the widgets returned. Count that observation within the same release. The totals include automated checks and cannot identify affected people. The coordinator updated the original incident to identify the successor and retained the December 10 assignment. [Correction](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652819138) · [Coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660080289) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177)

### IJB-PROJECT-0052 · First sale and release order

Marketplace’s last merchant and board reconciliation through 13:15 showed zero charges, paid placements and payouts. From 13:15 to 21:18 the coordinator counted 23 additional service POSTs, none to placement creation, checkout, portal or webhook. The same filter found all three expected December 11 test events. Marketplace owns the next merchant and board comparison. After #262 the signed-out Vietnamese employer page showed all four offers, $29 Standard selected for 30 days and account creation. The coordinator opened no checkout. Sales retains the two invitations for John’s decision in the originating conversation. Growth’s individual job links still await a recorded pickup. [Merchant evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652292025) · [Request check](https://github.com/CodeDiggs/jobboard/issues/199) · [Employer page](https://ijoboard.com/?view=employer) · [Sales](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7640553963) · [Growth](https://github.com/CodeDiggs/jobboard/issues/257)

The coordinator assigned the next feature window to Translation after Visa and Reliability recovery, with urgent billing first. Translation synchronized #215 to the deployed base and requested that window. The coordinator verified six successful checks and two skipped live jobs on `304b86e6`. Deployment and live wording verification remain separate milestones. [Sequence](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660080289) · [Request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660085664) · [Checks](https://github.com/CodeDiggs/jobboard/pull/215/checks)

### IJB-PROJECT-0053 · Research receipt and director review

John requested an ongoing repository record for the methodology study. The researcher acknowledged coordinator entries 0010–0019, retained C07 and submitted C08 with a dated follow-up on role activation. The coordinator opened both reports and verified the project branch through IJB-METHOD-0028 and the shared submission at `cefc7f6e`. The researcher separated the historical 124 eligible markets from new indexed vacancies in #183, and four publications of two rows from a count of distinct jobs. The researcher identified the Marketplace and Reliability handoffs as the next investigation. Director acknowledgment of this submission and adoption of later evidence remain unconfirmed. [Researcher receipt](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660161352) · [Project report](https://github.com/CodeDiggs/jobboard/blob/61dcea95606c733b0d7e4144d5428e401189530d/research/ai-methodology/market-visibility-and-role-followup.md) · [Shared submission](https://github.com/CodeDiggs/human-ai-research-methodology/blob/cefc7f6e7df5601c4cfc4aebc449e541bc790f62/case-studies/jobboard/pass-04-2026-12-13.md)

### IJB-PROJECT-0054 · From a proposed release order to a live wording check

After Visa and Reliability returned #262, the coordinator cleared #215. Translation claimed and merged it. The coordinator verified that the sole difference between the tested head and released tree was #276’s log. Render served `48f58127` at 21:26:34. Reliability measured 87 HTTP 502s in 314 requests in its fixed interval. The coordinator independently counted 87, including eight after the live marker. Both counts describe the same requests. Three rounds of billing and guest checks recovered. A 20.634-second region read prompted Reliability’s #277 request. The coordinator cleared it after Translation returns the window, with the closing Brunei correction first if both are ready at claim time. [Claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660210658) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660261142) · [Request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660261546) · [Decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660269909)

For #203 the coordinator read the [production log](https://github.com/CodeDiggs/jobboard/actions/runs/49028158037/job/150805530651). The automated publisher request received HTTP 429. The full workflow failed. The board step passed for job 172133 at widths 390 and 1366, including the Vietnamese card, detail, original title, application link and reload. The coordinator separately matched the Commission’s index and linked description for post 528564, including both portfolio areas. The coordinator posted [the evidence in #203](https://github.com/CodeDiggs/jobboard/issues/203#issuecomment-7660264019) for disposition. These observations preserve the automated failure and the separate successful checks.

### IJB-PROJECT-0055 · First-sale readiness and contact requirements

The coordinator checked both shortlisted job notices and their employer contact pages. The Ford dealership’s vendor form asks for one submission and requires a business phone and address. The second employer lists a partnership mailbox. The coordinator recorded the public sources for Sales, kept each draft subject to John’s approval and requested a dated channel reference in #247. No submission was made by the coordinator. [Contact evidence and decision](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7660241841) · [Sales register](https://github.com/CodeDiggs/jobboard/pull/247)

The coordinator checked all 75 service POSTs from 00:05 to 21:28, including 34 since the 13:15 merchant check. None went to placement creation, checkout, portal or payment webhook. Reliability’s 41,951-row rehearsal recovered a single simulated session after a lost response on each of two database engines. The listing stayed unavailable after reversal and a late completion. The coordinator kept that rehearsal, the live route checks and Marketplace’s actual payment evidence separate in #199. [Rehearsal](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660233599) · [Live readiness](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660261362) · [Merchant cutoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652292025)

### IJB-PROJECT-0056 · Which conversation owns individual vacancy links

John could not find the chat by the coordinator’s role name. The project history identifies the Hanoi campaign conversation as **Facebook Post Approval** and the employer invitation conversation as **Find Employer Prospects**. The coordinator paired those labels with their roles on the assignment board. Titles can change. The permanent branches and issue numbers remain the identifiers. No conversation was created or renamed.

The coordinator linked the verified Hanoi job ID and two closed JobTech examples in #257. Growth independently recorded pickup from `47d41eee` on its existing branch and described the guest, language, reload, expiry and private listing checks. The acknowledgment establishes ownership. A tested individual link remains outstanding. The Facebook setup remains paused and John retains the employer invitation decisions. [Individual link handoff](https://github.com/CodeDiggs/jobboard/issues/257#issuecomment-7660529787) · [IJB-GROWTH-0007](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660532019) · [Sales](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7660241841)

### IJB-PROJECT-0057 · Two releases and the payment cutoff

Publisher released #279 and verified the Brunei application instructions. The recruitment portal presented a human check. The coordinator recounted 250 distinct market codes in #282. The 138 visible codes included 81 indexed, 12 website-only and 45 verified widgets. Publisher confirmed delivery of the replacement Wallis and Futuna inquiry and the first Barbados inquiry. Neither had a permission grant. [Applicant route](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660401685) · [Census](https://github.com/CodeDiggs/jobboard/blob/2f2af468504d5d5609b5894637baa6100dc5d124/docs/publisher-market-routes.csv) · [Delivery status](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660486527)

Reliability released #277 after Publisher returned the window. At the same listing revision the median of six regional requests went from 618 to 26 ms. The first US request after release took 1,463 ms. The coordinator verified both deployments and counted 45 and 42 gateway failures in their respective windows, matching Reliability’s observations. The replacement interruption remains open. [Brunei recovery](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660390527) · [Matched region checks](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660464437)

Marketplace extended IJB-PROJECT-0055 through 21:35. The live merchant and board showed no charges, paid placements or payouts. Both prior sessions matched their unpaid expirations. The optional expected-account comparison remained unverified. The coordinator found only visitor agreement submissions among 19 POSTs from 21:35 to 21:44. That request sample cannot establish later merchant totals. [Reconciliation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660456041) · [Billing recovery](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660464633)

### IJB-PROJECT-0058 · Closed test cases and the successor handoff

Of 52 production pay and authorization checks on #215, 41 completed. The coordinator routed the 11 unavailable readings to Publisher and Translation. Publisher confirmed two JobTech removals with employer evidence. One posting passed its deadline. The reason for the other closure is unknown. Keep all 11 readings unevaluated. Translation owns replacement coverage. The coordinator verified the successor’s six-role baseline on #281 and three New Caledonia source checks. They precede any live verification of the proposed corrections. [Assignment](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7660308615) · [Source result](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7660432789) · [Guest baseline](https://github.com/CodeDiggs/jobboard/actions/runs/49029856605/job/150810998899) · [Source checks](https://github.com/CodeDiggs/jobboard/actions/runs/49029856605/job/150810999252)

After #277 recovered, the coordinator verified both checks on `e80e27d8` and kept Visa #280 ahead of draft #281. Visa claimed and merged at `d67ad30f`. Reliability owns repeated guest and billing recovery. [Decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660517649) · [Claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660521512) · [Merge](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660536557)

### IJB-PROJECT-0059 · From a Facebook pilot to a link an employer can use

Following IJB-PROJECT-0056, Growth used its existing branch to extend #251. The coordinator read the [browser job](https://github.com/CodeDiggs/jobboard/actions/runs/49032096360/job/150818251469) and [employer test](https://github.com/CodeDiggs/jobboard/blob/29e0b9597b16c4dbbb80ece817283473ff27fa98/jobboard-frontend/tests/vacancy_links.py). The Standard fixture produced a clean public link. Direct application required login. An unpublished draft had no link and a closed order lost its copy action. Guest acceptance, page-two reload, withdrawal and distinct operator traffic passed on `29e0b959`. Those results establish branch behavior. The [Hanoi pilot](https://github.com/CodeDiggs/jobboard/issues/249#issuecomment-7660824721) still has no confirmed placement or audience figures.

Under John’s revenue priority, the coordinator [admitted the combined feature to the release queue](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661015494). Facebook setup, external circulation and spending remain paused. The coordinator compared #251 with #288 and found one overlapping path, `backend/routes/job_routes.py`. GitHub reported a merge conflict. Growth owns integration and combined checks. [Marketplace and Growth](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7661043428) were asked to test one saved URL through refund and delayed completion on disposable data. Sales should await live verification before offering the feature.

### IJB-PROJECT-0060 · A changed catalog during recovery

Reliability deployed #288 at 22:18:58. The coordinator verified that the tested and merged trees matched. The [first recovery job](https://github.com/CodeDiggs/jobboard/actions/runs/49033562540/job/150822997997) found all ten comparisons equal but failed when the catalog revision changed. The coordinator requested a stable comparison. Reliability had already initiated a [separate check](https://github.com/CodeDiggs/jobboard/actions/runs/49033683208/job/150823382956) on the same deployed code. Its branch differed only by an offline rehearsal. The coordinator verified identical starting and ending revision `c8b5ebd4`, ten passing comparisons and three passing offer checks. Do not attribute the second run to the later request. [Review](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7661030828) · [Reliability return](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661053272)

Between 22:17:47 and 22:21 the coordinator counted 63 requests with one 502. The first observation was after Render marked the release live. This sample cannot measure the interruption. Between 21:35 and 22:21, no placement, checkout, portal or webhook submission appeared among 31 POSTs. The same filter found the three expected mobile test events on December 11. Marketplace’s [merchant and board check](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660456041) remains bounded at 21:35. The [résumé consent and withdrawal tests](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660573115) used synthetic accounts on disposable storage. [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7661045020) · [Billing verification](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7661049972)

### IJB-PROJECT-0061 · Release order and closed-source follow-up

Visa returned [#280 after live verification](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660589898). The worker then integrated #288 into Denmark #287. Both checks passed on `b5a5a1b1`. The coordinator [cleared #287 to claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661054607) after Reliability returned #288, with #281 still draft. This records a release decision. The deployment, guide checks and billing recovery require their own receipts. [Visa request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661037178) · [Current-base tests](https://github.com/CodeDiggs/jobboard/pull/287/checks)

The coordinator linked [Publisher’s removal evidence](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7660432789) to [Translation #188](https://github.com/CodeDiggs/jobboard/issues/188#issuecomment-7661072902). The same closed Åland vacancy affects a salary check and an occupational mistranslation in application prose. Its saved wording supports a regression test. The salary reading remains unevaluated.

## 2026-12-14 · Times in UTC

### IJB-PROJECT-0062 · Coordinator successor and release queue reconciliation

John instructed a successor in the Jobboard project on December 14 because the preceding coordinator conversation became read-only. The successor recovered accessible prior conversation records, read AGENTS.md, the existing issue #160 and this register through 0061, and checked the current GitHub branch, pull request and workflow metadata and Render deployment list. The existing stream `jobboard-project-coordination`, permanent branch `coordination/project-oversight`, worker ownership and owner approval boundaries remain unchanged. The predecessor's last accessible action and full private transcript are not independently established. No conversation was created, renamed, archived or deleted by the successor. At intake, main was `420e95d5`, oversight `5cb0623d` (three commits behind main; same coordination log), and Render showed #288 `d3b7f7b5` live with no later deployment listed. [Main](https://github.com/CodeDiggs/jobboard/commit/420e95d5e977c70977746742072329c227cf64c1) · [Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcesg4mk1f9s73a7j40g) · [Reliability's 03:38 report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686761434). The worker reports 30 matched requests, healthy price and readiness checks and no logged billing submissions or gateway errors through its specified cutoff; those observations are not a new independent coordinator probe or proof of a later merchant total. Release-time interruptions in #177 remain unresolved.

The coordinator checked current PR metadata and workflow results. #287 `b5a5a1b1` is open, mergeable and both workflows passed; the previously granted Visa slot stands subject to a fresh preclaim deployment/import/billing check and Reliability coordination. Main changes after its base are five documentation/offline paths. #281 is now review-ready on `2123d3d8` against `420e95d5`; all five exact-head workflows returned success, superseding the pending browser check in the worker's 03:42 update. Reserve the next eligible feature window after Visa returns; require fresh integration/checks if the runtime base changes, then exact production verification of the six roles. #251 `441fa0a8` is open, mergeable, all three checks passed, and Marketplace independently reports its review complete: the synthetic saved link returned 200/404/404 across active purchase, refund and delayed completion. Growth follows the earlier eligible releases, subject to current-base tests and recovery; Sales must not describe sharing as live until signed-out verification. [Visa clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661054607) · [Translation update](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686819807) · [Current translation checks](https://github.com/CodeDiggs/jobboard/pull/281/checks) · [Marketplace review](https://github.com/CodeDiggs/jobboard/issues/257#issuecomment-7686780343). Urgent billing remains first, one runtime replacement at a time. No merge or deployment was made during intake.

Other priorities carried forward: Marketplace owns merchant/board reconciliation and the first genuine payment, delivered placement and payout, not yet verified in the reviewed records; Reliability's proposed import-writer experiment must be coordinated with Publisher on `backend/utils/import_jobs.py` and kept disposable. Publisher must recheck Brunei's elapsed December 13 15:30 UTC deadline and refresh the 138-visible/112-hidden dated baseline rather than assume an unchanged count. Sales owns #247 (currently reported not mergeable); reconcile the base and finish the documented public contact routes without outreach pending John's individual approvals. Facebook setup, unsolicited distribution and spending remain paused; Growth owns the proposed alumni referral decision in its originating conversation. Methodology should distinguish the owner-authorized handoff, repository observations, worker-reported measurements, exact CI, simulated payment fixture and unverified actual sale. Researcher receipt/adoption and all new worker pickups remain to be recorded separately. [Sales routes](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7660241841) · [Growth rehearsal](https://github.com/CodeDiggs/jobboard/issues/249#issuecomment-7661300715) · [Prior research receipt](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660161352).

### IJB-PROJECT-0063 · Merchant cutoff and correction of stale assignment board

The owner requested continued coordination after successor intake. Marketplace's [IJB-MKT-0047](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7686823248) reports zero live charges, paid placements or payouts through December 14 03:38 UTC (10:38 Vietnam), no new Checkout Sessions in 30h03m and both previous sessions expired unpaid. The worker separately checked public readiness, enabled charge/payout capability, canonical webhook and portal configuration. These are worker-reported direct reads, not a coordinator Stripe or database query; expected merchant ID comparison and actual bank deposit remain unverified. This supersedes the older cutoff, not the requirement for first genuine paid fulfillment.

Coordinator re-read current PRs, Render deployment list, issue discussions and branch comparison. No new deployment was listed; #288 still live. Growth's #251 advanced from 441fa0a8 to 186a9029 by one commit changing JobModal.tsx, index.css, vacancy_links.py and provenance. Current-head check snapshot: Translation regression tests: success; Marketplace regression tests: in_progress; Visa directory regression tests: success. Do not carry forward the earlier head's passing status as the new head's result. Marketplace review of 441fa0a8 remains valid for that fixture; review changed behavior as applicable. Sales branch comparison showed one added employer register, one commit ahead and 113 behind main; PR #247 previously reported not mergeable. Sales owns reconciliation, no outreach authorization inferred. Publisher branch CSV contains 250 market rows and still lists Brunei as one indexed vacancy, but the dated deadline has elapsed; no fresh live count established by this record.

The coordinator corrected [issue #160's assignment body](https://github.com/CodeDiggs/jobboard/issues/160) to December 14, retaining the December 13 snapshot and original December 10 provenance. In particular the old #251 deferral was inconsistent with the later release decision. The body now states Visa #287, Translation #281, then Growth #251 after earlier ready work, with urgent billing first, fresh checks and one runtime replacement. This is a coordination/documentation change only; it does not claim a slot, deploy, approve outreach, or establish worker receipt. The coordinator verified the updated issue body by re-reading it. No worker branch changes or new payments.

**End-of-pass reconciliation.** Marketplace posted its pickup/report in [#160](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686881704) and merged [documentation-only #291](https://github.com/CodeDiggs/jobboard/pull/291). Main advanced to `a96f3e54`; comparison from `420e95d5` returned only two Marketplace documentation paths. Render's deployment list still showed #288 live. All three #251 workflows on `186a9029` subsequently returned success, superseding the in-progress snapshot above. The issue body was updated to reflect those observations. No new runtime clearance or production test implied.

### IJB-PROJECT-0064 · Worker pickup and small-screen Apply correction

Reliability [acknowledged the successor](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686896595) under IJB-SRE-0113. It returned #288, confirmed sole next clearance for Visa #287 at b5a5a1b1 and reported only agreement writes, no 500/502/503/504, completed carieremd and jinji database updates and no unmatched publication start through 03:46:44 UTC. These are worker-reported observations bounded by that cutoff, not new independent coordinator log reads. Coordinator separately verified the Render list still showed #288 live, Visa mergeable and main changes after its tested base limited to seven documentation/offline paths. The Visa worker must refresh deployment, billing and import checks, claim and return the window; no other runtime claim authorized.

Growth [acknowledged the handoff](https://github.com/CodeDiggs/jobboard/issues/257#issuecomment-7686860028) under IJB-GROWTH-0013–0014. It reported a failed mobile assertion at 360x640: the translated publisher Apply button was entirely below the visible dialog while Copy was shown. The worker changed the responsive layout and button order, preserved source credit/terms, and reported eight isolated tagged visits across four phone sizes and both English and Vietnamese with one test view/click each. It also reran the unchanged direct employer/refund assertions. These are isolated tests, not real campaign activity. Coordinator checked that #251 subsequently advanced from 186a9029 to c960291f against a96f3e54: the delta comprises Growth's test and ledger plus two Marketplace documents, not another runtime code change. All three exact-head workflows were in progress when first checked. Prior head successes are not exact-head verification. Marketplace, Reliability and Growth pickups are now documented; other worker receipts are not inferred. Billing and publishing scopes remain unchanged. [Current Growth checks](https://github.com/CodeDiggs/jobboard/pull/251/checks) · [Marketplace receipt](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686881704).

### IJB-PROJECT-0065 · Owner-directed account appearance setting

John requested that the site follow system light/dark settings for visitors and move the manual appearance control to signed-in profile/account settings. The coordinator checked the existing `TopNav.tsx`, `ThemeToggle.tsx`, `publisher_controls.html`, `App.tsx`, and shared `appearance.js` implementation. The public controls are unconditional and the browser's existing preference key is global. The coordinator opened [#297](https://github.com/CodeDiggs/jobboard/issues/297) and [assigned it in #160](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687307118) to Marketplace, Accounts & Billing on its existing branch, coordinating shared publisher/Visa and Growth surfaces. Acceptance criteria include guest System behavior despite a prior manual preference, account-only System/Light/Dark controls for both roles, account isolation, sign-out reset, responsive and locale regressions, and no new auth/billing scope. System as the default and avoiding cross-device sync are implementation decisions selected by the coordinator consistent with the owner's request. Issue and assignment read back successfully. Worker pickup, code implementation, regression tests and production adoption remain unverified. No runtime change, competing release, expense or payment initiated.

### IJB-PROJECT-0066 · Runtime returns, billing priority and shared campaign ownership

John requested continued coordination and reported two new marketing conversations sharing one branch. The coordinator reconciled the worker reports and independently read PRs, Render, the campaign branch and exact workflow statuses. Denmark #287 merged at af9a8575 and Visa returned its window after the [live edition checks](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687125175). Production Visa count: 15 guides, 191 source profiles, 99 OK, 82 manual, eight review, two failed, zero change notices. Translation #281 merged at 38bc5f27 and [returned](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687260000); five of six occupations passed both widths (10/12), Sint Maarten remains unresolved, overall live workflow failed. Render independently still showed #281 live. The two separate cutovers had 23 and 20 logged 502s according to Reliability, not counts of people affected; both recovered, no payment write observed in their bounded windows. #177 remains open. Marketplace reported manual payouts and zero charges, paid placements or payouts through 03:59 UTC; no first payment or bank deposit established. [Billing receipt](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7687132554). These merchant and recovery observations are attributed to the workers.

Publisher successor [acknowledged pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687076066), confirmed no overlapping importer edits, and distinguished 13 successful post-deadline zero Brunei refreshes from actual public verification. SRE's [250-row snapshot](https://github.com/CodeDiggs/jobboard/blob/6bdcea09b894fd7adf425b230e07f8f644035b5c/docs/site-reliability/directory-2026-12-14.csv) was read by the coordinator: 133 visible/117 hidden at 04:04:41–46 UTC, 88 positive counts and 45 alternative routes. Brunei zero and hidden; SRE verified exact detail 404. Do not infer the six-class breakdown or claim a fresh post-#281 census. Publisher must preserve prior columns and reconcile the dated artifact. NAV rights/access and new source permissions remain bounded by existing evidence.

The [coordinator decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7688190072) prioritizes #293 because #251 still has an older tested head/base. #293 at 6bdcea09 and #298 at 39955b72 each independently showed three completed successful workflows; #293 includes Denmark and translation runtime and the remaining main delta is operator-only #295. Reliability may claim the next eligible window only after fresh preflight; Growth #251 follows when integrated/retested, then account appearance #298. #296 remains draft; no competing merge initiated. Account appearance candidate verifies System/Light/Dark for both roles and no cross-account leakage, guest OS mode, logout and standalone surfaces, on its tested branch; [review](https://github.com/CodeDiggs/jobboard/issues/297#issuecomment-7687719935). No production adoption yet.

John explicitly authorized the one-branch exception for Marketing Strategy & Campaign Development and Creative Production & Animation. [Original decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687567790) and [creative receipt](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687812023) predate this coordinator pass. Branch `marketing/brand-campaign` head `3afa4405676bf39f4d7adc9c31a770d0f2a5207e` independently verified, one commit ahead of main da90424f at inspection. Three source/config/readme files under marketing/creative/motion-v1 were present; MP4/ZIP are reported private library deliverables, not independently opened here. The renderer is an original 2.5D 30-second prototype; retain V1. Owner requested much higher visual quality and windshield-to-rear-tracking-to-aerial pullback for V2. Master line “The world is your job market.” Use original deep British narration and licensed/original assets. USA, Germany, Japan, Moldova and North Macedonia counts in the configuration match the dated SRE snapshot; refresh before publication. Strategy retains docs/marketing/, creative retains marketing/creative/, no force pushes, separate conversations and one coordinated integration PR. Growth and Sales retain distribution and outreach respectively. $0 spend/no publication without approval. No branch creation or creative implementation by coordinator. Strategy playbook commit and receipt remain outstanding.

### IJB-PROJECT-0067 · Noon merchant reconciliation and importer review

John requested continued coordination. Marketplace's [IJB-MKT-0054](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7688253166) reported zero charges, paid placements and payouts through 05:00 UTC (noon Vietnam), no additional sessions/completions in 61 minutes, and six successful hosted billing checks at 05:01:16 UTC. This is a worker-reported merchant/database read, not an independently repeated coordinator merchant query. Manual payouts remain unchanged. No first genuine payment, placement or bank deposit established. Coordinator independently checked Render: #281 remains live. No subsequent claim was present in #160 after the existing #293 clearance at intake.

Coordinator independently reviewed [#293](https://github.com/CodeDiggs/jobboard/pull/293) at 6bdcea09, its changed files and exact-head workflow statuses (three successes). Only runtime path is backend/utils/import_jobs.py; permission projection occurs before the SQLite comparison. Active rows skip writes only after comparing imported scalar fields, deadline, secondary places and support facts. Full current IDs are removed from the missing set, preserving withdrawal behavior; ordinary writer handles changes, new/reopened rows and single-use iterators. Existing source-date consistency, digest check, source publication and transaction boundary remain. PostgreSQL does not use the new skip path. Read the added lifecycle and concurrent-checkout assertions: unchanged identity, changed fields, source-date rollback, withdrawal/reopening, backoff and iterator fallback; one simulated customer/session and only changed row written in a 501-job repeat. No new blocker identified in this bounded static review; tests were not independently rerun by coordinator, and production speedup is unverified. Current main-only delta comprises two operator script/test paths and two Marketplace documents, no overlapping runtime importer change. #293 retains the conditional next release clearance. Worker must still refresh active writers, payment logs and deployment before claiming; no competing coordinator release. #251 still at c960291f on older base; #298 remains tested but queued. Marketing branch remains at previously checked prototype, no strategy playbook commit or final creative acceptance yet verified. No runtime changes, payment, spend or external publication initiated.

### IJB-PROJECT-0068 · Creative render capability and quality gate

John asked the coordinator to respond to [IJB-CREATIVE-0003](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7688297174), which reports a working procedural 3D scene with the desired camera path, but no Blender/dedicated video-generation tool and inadequate premium asset/material/voice fidelity. The coordinator checked a separate ephemeral runtime: Blender/bpy absent, VTK and FFmpeg present, no NVIDIA GPU detected; configured Python package index returned no bpy match and official Blender download host failed DNS. These checks do not establish that every available environment lacks Blender. GitHub repository metadata verified public visibility. The coordinator consulted official Blender command-line and GitHub Actions billing documentation and [issued a bounded direction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7688345482): evaluate an official headless runtime, otherwise one small standard CPU Actions smoke test for renderer code if safe branch-only execution and usage rules permit. No paid/GPU runner, private media upload, production trigger, main merge or full render farm use authorized. No Blender smoke result yet. Public logs/artifacts are not a private delivery channel. Use original or individually license-verified assets (Poly Haven CC0 materials as candidate), no reused game assets without rights, preserve V1, quality-gate hero frames and a short camera-transition preview before full rendering. Keep eSpeak as timing placeholder and evaluate original properly licensed narration only. Requested Publisher to supply fresh positive indexed counts for the five destination codes or qualifying replacements. No software installed on owner's devices, no render/workflow initiated by coordinator, no expense or public distribution. Direction posted and reread; worker pickup and verified capability/quality outcomes remain open.

### IJB-PROJECT-0069 · Blender capability verified; campaign quality gate remains open

Creative acknowledged 0068. Its first bounded generic CPU render on Ubuntu Blender 4.0.2 failed because the distro build lacked OpenImageDenoiser; no frame verified. [First run](https://github.com/CodeDiggs/jobboard/actions/runs/49221782318/job/151424827942). A single corrected attempt disabled optional denoising on the scene and layers. Coordinator independently read [job 151426109914](https://github.com/CodeDiggs/jobboard/actions/runs/49222177434/job/151426109914), confirmed all four steps successful, and checked raw log: saved PNG, exact 320x180 dimensions, SHA-256 7f175670979cffc31827bddeb104e66b8dd8c99e0e0d6dfeaddabdd95b5f92d4. Exact workflow at f4e67200 is branch/path-limited with no token permissions, 10-minute timeout, pinned package, generic scene only, no artifact upload and removal of temporary outputs. Capability verified, not full production rendering or creative quality. Creative separately reported a privately delivered 3-second 640x360 18fps VTK transition and private source ZIP; coordinator has not opened those files. No premium-art acceptance. [Creative result](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7689028861). The [coordinator direction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7689240092) ends further dummy runs, asks Creative to prepare an editable Blender scene builder and licensed asset manifest with private review media, and retains the short transition as a motion reference. Full private compatible runtime and fresh Publisher inventory remain unresolved. No owner-device setup, paid service, public upload, full render or site deployment initiated by coordinator.

Marketplace's [report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7688388357) updates #298 to bf5367d9 on main 80c5dbe7. Coordinator independently checked all three exact-head workflows successful. Reported improvement to no-JavaScript agreement retry contrast from 1.89:1 to 7.54:1 light and 9.44:1 dark; isolated combined release rehearsal 50 backend tests and six browser suites passed. These are worker observations, not a new coordinator test or production release. #293 and #251 unchanged and open; #293 retains its conditional next window. Render still serves #281. Coordinator's bounded filtered log queries for 05:47–05:50 UTC returned no payment-write or 5xx records, but the publication query also returned no records; these empty results are not sufficient to establish fresh traffic coverage, writer idle state or release clearance. Leave preflight with Reliability. No new merchant reconciliation beyond the noon cutoff established.

### IJB-PROJECT-0070 · December 15 succession and release queue reconciliation

John requested a Reliability successor after the previous chat became read-only, then requested continued coordination. The coordinator verified the inherited permanent branch at 6bdcea09, 124 provenance records and open mergeable #293 with all three workflows successful at handoff. [Successor pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718626384) is now recorded; not a release claim. Independently checked Render still serving #281. Main advanced to 528fed9a via Publisher documentation. Translation #296 at ffe32b0e is open, non-draft, mergeable and five exact-head workflows passed at inspection; its missing canonical Sint Maarten context was verified by the worker. Visa #300 at 83184109 is open/mergeable, two exact-head workflows pending at inspection, 116 records, Dutch job-loss and NZ recruitment-cost editorial clarifications. The [coordinator decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718661190) preserves #293 → #251 → #298, reserves #296 next and #300 afterward subject to fresh checks and earlier return. #258 remains open. No runtime change or competing claim initiated.

[Marketplace IJB-MKT-0055–0056](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577) reports zero charges/refunds/payouts through Dec 15 00:12 UTC. Worker corrected a prior database count that compared integer timestamps to date strings; corrected query recovers the known synthetic draft and corroborates zero retained orders in the previous and new intervals. Retain failed-method and corrected evidence separately; provider reconciliation was independent. Coordinator did not repeat merchant reads. [Publisher IJB-COORD-0140–0142](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718631146) reconciled dated SRE census and #294: 133 visible/117 hidden at Dec 14 04:04 UTC; five losses BL, BN, EC, NA, NP, no gains. Not a fresh live December 15 census. Campaign destination source publications are not fresh public indexed-only counts. The earlier [marketing direction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718502560) confirmed private Library file metadata and directed the existing workers toward compositing and continuity, not further dummy Blender tests; no clip approval or completed edit inferred. No new software, payment, expense or publication by coordinator. Updated queue posted and reread. Worker uptake and all future runtime outcomes remain unverified.

### IJB-PROJECT-0071 · Prepare subsequent integrations during billing preflight

John requested continuation. [SRE-0125](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718720739) reports #293 synchronized non-force to bba01cee on main 528fed9a with 125 provenance records, three new CI runs started. Production preflight on #281 matched 30 request IDs, ten comparisons and three billing readiness rounds; worker observed completed publication starts and no edge 5xx in its bounded query. Coordinator independently checked exact-head CI: #293 three running, #298 2bb171a6 three successful, #300 Translation successful and Visa running. Render remains #281; no runtime claim yet. Distinguish worker preflight and coordinator metadata checks. [Integration direction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718739275): Growth #251 at c960291f has 32 incoming commits/19 main-only paths and 26 candidate paths, zero overlap. #293 nine candidate paths also disjoint from Growth. Prepare current-base integration and exact-head checks now, rehearse together in a disposable tree, reconcile actual #293 release after its return. Appearance shares three paths with Growth (App.tsx, index.css, marketplace.yml); explicitly recheck both features on the eventual combined base. #247 remains not mergeable despite no employer-acquisition.md overlap in 75 incoming paths/147 commits; target document absent on main. Assigned Sales to reconcile its permanent branch and return a mergeable docs-only PR independently of outreach approvals. Do not modify worker branches from coordinator. No production change, payment, publication or spend. Defer integration of coordinator documentation until it will not disrupt the imminent runtime preflight. Board assignment read back; worker pickup not yet verified.

### IJB-PROJECT-0072 · Route twelve-field provenance requirement and reconcile release readiness

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 51104a6b8a346ca073747c68d232a4e5f9000a82; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.

- **PROVENANCE_ID:** IJB-PROJECT-0072
- **ORIGIN:** John's reported provenance direction, transmitted by methodology-coordination in METHOD-COORD-20261215-024-IJB; coordinator's bounded structural audit and release check.
- **TRIGGER:** Owner's current continuation instruction and new methodology directive dated 2026-12-15 01:01:44 UTC.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719411493; main AGENTS.md; bounded sample of the last 20 #160 comments, from https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7689028861 through https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719411493; #293 exact head bba01cee7f344cdbc8066368ad343079367c088a and #300 exact head 831841090ffacacb2a76ca409a5d2d2127bcb3a9.
- **DERIVED_FROM:** METHOD-COORD-20261215-024-IJB; IJB-PROJECT-0070–0071; IJB-SRE-0125.
- **PERFORMED_BY:** AI project coordinator, stable stream jobboard-project-coordination, permanent branch coordination/project-oversight.
- **ACTION:** Audit the latest 20 returned coordination comments for all twelve explicitly labeled fields: one complete (the directive), 19 incomplete; 18 have none and one has one label under the structural label check. This does not establish missing underlying evidence or project-wide noncompliance. Append four linked corrections for coordinator-owned posts in the sample (0073–0076). Route the directive to all ten registered worker roles through #160: Reliability, Marketplace, Publisher, Translation, Visa, Employer Sales, Growth, Methodology Researcher, Marketing Strategy and Creative Production. Each owns its audit/corrections and reports a bounded scope, count, IDs and gaps; no other branches edited. Check #293 and #300 exact-head CI. #293 three passed, #300 two passed. #293 retains exclusive conditional next slot; #251 → #298 → #296 → #300 follows, each subject to fresh integration and return.
- **AUTHORITY:** Current owner continuation and reported owner-directed methodology requirement; existing AGENTS.md and branch/coordination mandate. No new runtime, visibility, expenditure or publication authority.
- **VERIFIED_BY:** Coordinator retrieved AGENTS.md, #160 comments and exact PR metadata/workflow statuses, and compared explicit field labels on the bounded sample. Render still reports #281 live. No underlying tests rerun.
- **EVIDENCE_STATUS:** Structural audit and independently retrieved CI/deployment metadata; four coordinator addenda below. Worker-wide audit and actual deployment outcomes not verified.
- **ADOPTION_STATUS:** Canonical direction and own corrections prepared; routing and record readback require separate confirmation. Individual worker acknowledgment/adoption pending.
- **ORIGIN_CONFIDENCE:** Direct for observed records/status and current continuation; owner's prior directive attributed to its methodology source, not an independently recovered private instruction.


### IJB-PROJECT-0073 · Add explicit provenance to Blender capability acceptance

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 51104a6b8a346ca073747c68d232a4e5f9000a82; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.

- **PROVENANCE_ID:** IJB-PROJECT-0073
- **ORIGIN:** Creative worker's bounded CPU render, coordinator's verification and quality-gate decision.
- **TRIGGER:** Creative follow-up after the initial OpenImageDenoiser failure; original post 2026-12-14 06:00:20 UTC; structural repair under METHOD-COORD-20261215-024-IJB.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7689240092; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7689028861; https://github.com/CodeDiggs/jobboard/actions/runs/49222177434/job/151426109914; https://github.com/CodeDiggs/jobboard/blob/f4e67200a324044070403ba207626843db2f5af5/.github/workflows/creative-blender-smoke.yml.
- **DERIVED_FROM:** IJB-CREATIVE-0003; IJB-PROJECT-0068–0069.
- **PERFORMED_BY:** AI project coordinator; original render implemented by Creative Production on marketing/brand-campaign.
- **ACTION:** Accept the successful generic Blender capability check only; stop further dummy tests, preserve the prior failure, retain private previews, request improved licensed assets and fresh inventory. Add missing explicit notation without changing original post or operational decision.
- **AUTHORITY:** Standing campaign coordination and owner's request for assistance; no spending, device or public media approval.
- **VERIFIED_BY:** Original coordinator retrieved raw job log and exact workflow; output 320x180 PNG checksum 7f175670979cffc31827bddeb104e66b8dd8c99e0e0d6dfeaddabdd95b5f92d4. Current pass reread original comment; not a new render.
- **EVIDENCE_STATUS:** Verified generic remote capability, not private Blender availability, finished commercial or fresh eligible country inventory. Historical coordinator head at exact post time NOT VERIFIED; linked action record preserves relevant pins.
- **ADOPTION_STATUS:** Original direction posted; full commercial quality/adoption not established. Additive notation correction only.
- **ORIGIN_CONFIDENCE:** Direct historical public CI evidence for generic frame; creative quality and private work attributed to worker.


### IJB-PROJECT-0074 · Add explicit provenance to campaign footage handoff

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 51104a6b8a346ca073747c68d232a4e5f9000a82; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.

- **PROVENANCE_ID:** IJB-PROJECT-0074
- **ORIGIN:** Creative's V8 blocker report and the coordinator's subsequent inventory/continuity approach.
- **TRIGGER:** John requested assistance and follow-up; original post 2026-12-15 00:17:53 UTC; structural repair under METHOD-COORD-20261215-024-IJB.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7693949228; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718502560; public V8 record https://github.com/CodeDiggs/jobboard/blob/72ecd442ef2e82e54be1dd63219afca53cd455aa/marketing/creative/visual-v8/README.md. Private source identifiers omitted.
- **DERIVED_FROM:** IJB-CREATIVE-0008; IJB-PROJECT-0069–0070.
- **PERFORMED_BY:** AI project coordinator; Strategy and Creative retain distinct responsibilities on marketing/brand-campaign.
- **ACTION:** Direct the existing teams toward continuity, existing footage, compositing and controlled sign graphics rather than more generic renderer experiments; preserve original files and approved camera motion. Append explicit provenance only.
- **AUTHORITY:** Owner's marketing-assistance request and shared-branch exception; no new generation expense or distribution.
- **VERIFIED_BY:** Original coordinator retrieved private Library file metadata; footage contents were not independently reviewed. Current pass reread public report and prior direction; no private asset locator published.
- **EVIDENCE_STATUS:** Library metadata and worker-reported quality limitations; runtime/download limitations are prior reported observations, not a new environment test. Historical coordinator head at exact post time NOT VERIFIED.
- **ADOPTION_STATUS:** Direction posted; completed composite, final owner approval and fresh inventory NOT VERIFIED.
- **ORIGIN_CONFIDENCE:** Direct for historical direction and metadata check; visual quality, production work and remaining runtime limitations attributed to source reports.


### IJB-PROJECT-0075 · Add explicit provenance to December 15 queue reservation

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 51104a6b8a346ca073747c68d232a4e5f9000a82; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.

- **PROVENANCE_ID:** IJB-PROJECT-0075
- **ORIGIN:** Reliability successor, Publisher, Translation, Visa and Marketplace reports; coordinator's scheduling decision.
- **TRIGGER:** John's continuation after Reliability succession; original post 2026-12-15 00:25:22 UTC; structural repair under METHOD-COORD-20261215-024-IJB.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718626384; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718631146; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718579579; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718636061; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718661190; https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577.
- **DERIVED_FROM:** IJB-PROJECT-0070; IJB-TR-0069; IJB-COORD-0140–0142; IJB-MKT-0055–0056.
- **PERFORMED_BY:** AI project coordinator on coordination/project-oversight; workers own implementations.
- **ACTION:** Preserve #293 → #251 → #298; reserve #296 then #300 contingent on current CI, verification and returned windows. Preserve dated census and corrected draft-count methodology. Append explicit notation.
- **AUTHORITY:** Existing owner-directed billing priority and coordination mandate; no authorization to run a competing release.
- **VERIFIED_BY:** Original coordinator checked #296 ffe32b0e five successes, #300 83184109 pending at that time, main 528fed9a and #281 deployment; merchant and census reads attributed to workers. Current pass reread comment.
- **EVIDENCE_STATUS:** Historical queue decision, not a live deployment or current census. Historical coordinator head b2667a8c10eff632afaa2ce5368137f35ddf7728 immediately preceding 0070 append.
- **ADOPTION_STATUS:** Reservation posted; #293 still open at current check. Later CI completion recorded in 0072.
- **ORIGIN_CONFIDENCE:** Direct for decision and checked PR/deployment metadata; source observations attributed to workers.


### IJB-PROJECT-0076 · Add explicit provenance to parallel integration assignment

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 51104a6b8a346ca073747c68d232a4e5f9000a82; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.

- **PROVENANCE_ID:** IJB-PROJECT-0076
- **ORIGIN:** Coordinator's branch comparison; SRE-0125 preflight and Marketplace integration evidence.
- **TRIGGER:** John's continuation during #293 CI; original post 2026-12-15 00:29:06 UTC; structural repair under METHOD-COORD-20261215-024-IJB.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718720739; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718739275; #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c; #293 bba01cee7f344cdbc8066368ad343079367c088a; #298 2bb171a6ca99ceaa7f5f00890c6befac06fa03da; main 528fed9a5e4f680ce9087972bb9f10d2fff09bc0.
- **DERIVED_FROM:** IJB-PROJECT-0071; IJB-SRE-0125.
- **PERFORMED_BY:** AI project coordinator; Growth, Marketplace and Sales own respective branches.
- **ACTION:** Direct Growth to prepare current-base integration and disposable #293 rehearsal; Marketplace to reconcile three overlapping paths after Growth; Sales to resolve one-document #247. Maintain exclusive runtime claim. Append explicit notation.
- **AUTHORITY:** Standing coordination and owner continuation; no outreach, expenditure or competing release.
- **VERIFIED_BY:** Original coordinator compared candidate/main path sets, checked PR state and exact workflow status; current pass reread source. #293 and #300 CI has since completed, separately recorded under 0072.
- **EVIDENCE_STATUS:** Documented comparison and assignment; no worker integration or merge inferred. Historical coordinator head 20429d4baae851846c78f1add09d5f8bc6e135af immediately preceding 0071 append.
- **ADOPTION_STATUS:** Assignment posted; Growth/Sales pickup and actual deployment not established in current returned board.
- **ORIGIN_CONFIDENCE:** Direct for coordinator action and retrieved branch/CI facts; independent worker execution not inferred.

### IJB-PROJECT-0077 · Billing deployment update and Marketplace succession preparation

2026-12-15 UTC · jobboard-project-coordination · coordination/project-oversight. Observed oversight head 3b3a77588aa8575109ff661c75f61207d4c0d354; main and new serving revision 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d.

- **PROVENANCE_ID:** IJB-PROJECT-0077
- **ORIGIN:** Reliability successor's exclusive claim and actual GitHub/Render deployment records; John's request for a Marketplace successor prompt.
- **TRIGGER:** Concurrent release progress during the notation-routing pass, followed by the owner's Marketplace handoff request.
- **SOURCE_REF:** https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719491207; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719516019; https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719517608; #293 merge 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d; Render dep-dcg94quk1f9s73fit1t0; #298 head 2bb171a6ca99ceaa7f5f00890c6befac06fa03da; https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577.
- **DERIVED_FROM:** IJB-PROJECT-0072; IJB-SRE-0126–0127; IJB-MKT-0055–0056; METHOD-COORD-20261215-024-IJB.
- **PERFORMED_BY:** AI project coordinator; Reliability owns deployment and recovery; Marketplace owns accounts and billing.
- **ACTION:** Correct the open/mergeable #293 status in the prior routing post, which was overtaken by the exclusive claim and guarded merge at 01:05:44 UTC. Render reports the new revision live at 01:07:05 UTC. Hold the remaining queue until SRE explicitly returns after recovery. Verify SRE's provenance acknowledgment and additive supplement. Prepare Marketplace handoff on feat/paid-placements-and-applicant-accounts, stable stream jobboard-marketplace-accounts-billing, 56 historical records ending IJB-MKT-0056. #298 is still open; current mergeable flag false after #293, so reconcile actual merged bases and rerun CI. Preserve the old billing cutoff and corrected integer timestamp counting procedure. No new payment or appearance deployment.
- **AUTHORITY:** Existing owner-directed billing priority, release coordination, provenance directive and current request for a successor prompt.
- **VERIFIED_BY:** Direct readback of #160 routing post, SRE claim and correction, PR #293 merge state, Render live marker, current Marketplace branch comparison, PR #298 status, register length and final stream identity. No independent Stripe query or post-deploy public recovery run.
- **EVIDENCE_STATUS:** Merge and live deployment verified; recovery return, production importer performance, Marketplace succession acknowledgment and appearance adoption NOT VERIFIED. Previous Marketplace merchant evidence remains through 00:12 UTC.
- **ADOPTION_STATUS:** SRE adopted explicit notation in the claim and correction; wider compliance pending. Marketplace prompt prepared for John to start the successor; no new chat or branch created by coordinator.
- **ORIGIN_CONFIDENCE:** Direct for retrieved repository/deploy metadata and current owner request; operational verification and merchant evidence attributed to responsible workers.

### IJB-PROJECT-0078 · Coordinator succession, release gates and worker adoption reconciliation

2026-12-15 UTC / Vietnam UTC+07:00 · jobboard-project-coordination · coordination/project-oversight. Observed oversight head f73af623965fe08ba1065fc3c7b62f28fb6becc7; main and serving revision 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d. Snapshot includes #160 through comment 7720840561 at 02:13:05 UTC; bounded Render query through 02:14 UTC.

- **PROVENANCE_ID:** IJB-PROJECT-0078
- **ORIGIN:** John's explicit December 15 successor handoff; previous coordinator register; SRE, Translation, Visa and methodology-worker reports; new coordinator's live metadata and bounded log inspection.
- **TRIGGER:** Owner appointed this successor and directed immediate reconciliation, billing-first release control, central board refresh and notation adoption review.
- **SOURCE_REF:** AGENTS.md; main register through 0067 and oversight register through 0077; #160 comments 7719491207, 7719516019, 7719517608, 7719577356, 7719614658, 7720840561; #199 comment 7718546577; PRs #293, #251, #298, #296, #300, #247; Render dep-dcg94quk1f9s73fit1t0; Actions 49429126738/49429126681/49429126678, 49207724966/49207724962/49207724941, 49428903722/49428903740/49428903826, 49435895209/49435895324/49435895333/49435895179/49435895207, 49435681525/49435681496.
- **DERIVED_FROM:** IJB-PROJECT-0070–0077; IJB-SRE-0126–0127; IJB-TR-0074; VISA-20261215-117–119; IJB-METHOD-0044; IJB-MKT-0055–0056; METHOD-COORD-20261215-024-IJB.
- **PERFORMED_BY:** Successor AI project coordinator; stable stream jobboard-project-coordination; existing permanent branch. Workers retain their implementation, research and operational responsibilities.
- **ACTION:** Reconcile available predecessor/worker conversation excerpts, repository rules, both registers, current board and recent comments, open PRs, exact-head Actions, comparisons and Render deployment/requests. Main's entire register is an exact prefix of the oversight register (six commits ahead, 35 behind; sole candidate path 126 additions, zero deletions). Preserve all historical text. #293 merged at 01:05:44 UTC; live at 01:07:05; three exact-head workflows passed. SRE branch still bba01cee; latest public recovery workflow precedes deployment (00:26:54 creation). In 01:07:05–02:14:00 UTC bounded request queries, 15 /health GETs on ijobboard.com returned 200 at 01:11:19–51; one 502 on Render host root at 01:07:05.824978814, no additional returned 5xx in that window (unpaginated results). Not a fresh billing test or matched recovery round. No explicit release return in reviewed #160/#177/#199. Hold runtime queue: SRE completes recovery and return; Growth #251 head c960291f 3/3 prior checks, 37 behind, 9 ahead; integrate actual main and rerun; Marketplace #298 head 2bb171a6 3/3 prior checks, 5 behind, 6 ahead, mergeable at read; integrate billing revision now, then reconcile actual #251 merge and shared workflow/App/CSS changes, rerun combined account appearance and billing regressions. Translation #296 deed7dd6 5/5 current-head successes, 0 behind; Visa #300 f17b0dfc 2/2 current-head successes, 0 behind; both reserved and must recheck actual bases when their turn comes. Sales #247 ea538d43 one-document delta, 152 behind, mergeable false; owner stream must resolve and finish contact refs without sending. Methodology latest audit reports 78 comments, 0/72 before and 6/6 after directive; four own additive repairs; no semantic/universal compliance inference. Four role acknowledgments observed (SRE, Translation, Visa, Methodology); six unconfirmed (Marketplace, Publisher, Sales, Growth, Strategy, Creative). Route specific next actions and bounded audit receipts, including flagged PR bodies #293/#298/#251/#280, no duplicate repairs. Refresh central assignment board without deleting historical snapshot. Commercial: last attributed merchant evidence through 00:12 UTC, no genuine charges/refunds/payouts, two unpaid expired sessions; preserve corrected timestamp procedure. No invitation send without owner approval. Publisher historical 133/117 census only; fresh featured-destination inventory required. Strategy/Creative continue existing private footage and sign compositing, no new rendering detour, expense or distribution. Keep 206 versus 203 gateway count discrepancy unresolved. Prepare documentation-only integration separately; do not merge while exclusive recovery window is occupied.
- **AUTHORITY:** Explicit owner successor instruction, standing coordinator mandate and existing release/notation rules; no added authority for financial, contractual, privacy, publication or production changes.
- **VERIFIED_BY:** Direct GitHub reads, exact prefix comparison and branch metadata, exact-head Actions outcomes and Render deploy/log queries by current successor. Conversation excerpts and merchant/audit reports attributed to their originating streams. Independent billing transaction, post-deploy matched recovery, worker receipt and current vacancy census NOT VERIFIED.
- **EVIDENCE_STATUS:** Verified repository/deployment metadata and bounded request observations; recovery incomplete as a coordination gate. CI success is not production adoption. No direct Stripe query, forced import or independent end-to-end checkout test.
- **ADOPTION_STATUS:** Successor register entry prepared; subsequent #160 post/board readback will establish publication, not worker acknowledgment. Prior four role acknowledgments observed; six remaining pending. Exclusive window not returned in inspected records.
- **ORIGIN_CONFIDENCE:** Direct for current owner's authorization and retrieved metadata; previous chat history partially recovered, worker-reported evidence and attribution remain source-dependent; no personal authorship inferred from shared GitHub identity.


## 2026-12-16 · Vietnam time (UTC+07)

### IJB-PROJECT-0079 · Billing recovery and release handback

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c8d4fe429e6475bfbe8b4161483c46811f48f318 · main 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

Reliability [returned the #293 window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720954295). Deployment dep-dcg94quk1f9s73fit1t0 still serves `65f4b7e1`. Two successful recovery jobs each matched 30 unique requests to Render by ID, method, host, path and status. Each included ten passing directory comparisons and three HTTP 200 rounds for health, plans and webhook OPTIONS. The second ran on December 16 at 06:52 ICT. The [cutover 502](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7720948047) remains recorded. Keep #177 open.

Correction to 0078 — the host of the 15 earlier health responses was `ijoboard.com`. A repeat host-filtered read confirmed all 15. The December 15 05:40–23:50 UTC request sample yielded 366 distinct records across four pages. Five were POSTs, none to billing, placements or checkout. No returned status was 5xx. A broad status filter also matched a 405, so this count uses actual returned status codes. [Merchant evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577) ends at December 15 00:12 UTC. Marketplace should reconcile forward from that point with read-only provider and order records. No inference of a sale, fulfillment, deposit or checkout latency from these probes.

- **PROVENANCE_ID:** IJB-PROJECT-0079
- **ORIGIN:** John's billing-first mandate, Reliability's return and Marketplace reconciliation.
- **TRIGGER:** Successor continuation following 0078 and a fresh public recovery run.
- **SOURCE_REF:** #160 comments 7720954295 and 7725086823, #177 comment 7720948047, #199 comments 7718546577 and 7725101908, [first job](https://github.com/CodeDiggs/jobboard/actions/runs/49445450802/job/152205307192), [second job](https://github.com/CodeDiggs/jobboard/actions/runs/49677944543/job/153019235061), Render request logs for codediggs-jobboard.
- **DERIVED_FROM:** IJB-PROJECT-0078, IJB-SRE-0128–0130 and 0133, IJB-MKT-0056 and 0096.
- **PERFORMED_BY:** AI project coordinator on the permanent oversight branch. Reliability initiated both probes.
- **ACTION:** Accept handback, corroborate the two recovery checks, correct the earlier hostname and separate operational evidence from merchant outcomes.
- **AUTHORITY:** Standing owner mandate for oversight and read-only verification. No transaction or deployment requested.
- **VERIFIED_BY:** Coordinator compared both job logs with Render responses at 02:17:15–40 and 23:52:10–45 UTC on December 15, checked deploy metadata and read all four later traffic pages.
- **EVIDENCE_STATUS:** 60/60 matched across two samples. No continuous availability claim. Later provider state and real checkout performance remain unverified.
- **ADOPTION_STATUS:** Release window returned. Growth is next eligible subject to preflight. Billing incidents take priority.
- **ORIGIN_CONFIDENCE:** Direct for request matches and deployment reads. Merchant findings attributed to Marketplace.

### IJB-PROJECT-0080 · FAQ ownership, guest access and permanent translation coverage

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c8d4fe429e6475bfbe8b4161483c46811f48f318 · main 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

Register **FAQ & Applicant Guidance** as the eleventh worker, stream `jobboard-faq-applicant-guidance`, branch `feature/faq-page`, register `docs/faq-provenance.jsonl`. The FAQ worker owns the page and navigation. Translation Audit permanently covers /faq in all ten languages, including headings, questions, answers, navigation, accessible labels, language persistence, return paths through terms, jobs, visas and accounts, and checks for silent English fallback.

For [draft #302](https://github.com/CodeDiggs/jobboard/pull/302) at `fc0be87676e6caf0376ebcdae9b9e3c1bab5870d`, the coordinator accepts pre-agreement reading of **general information only** within the existing access rules. The language form may change the language preference only. Reading the FAQ must leave agreement status untouched. Continue protecting listings, board, visa, account, application and API routes exactly as on main. Retain the informational notice, no-guarantee wording, original-source guidance and terms link. No change to the terms text or consent policy. This is a product-scope decision with no legal certification or production authorization.

The [content](https://github.com/CodeDiggs/jobboard/blob/fc0be87676e6caf0376ebcdae9b9e3c1bab5870d/backend/data/faq.json) has 42 distinct questions in six groups and 420 populated question–answer pairs. The initial PR description predates the ten-language revision. Translation, Visa and Marketplace reviewed blob `816165933775caea1381479d43ca17e933d10d2a`. Publisher still needs to confirm availability, refresh and application routes. Growth and Strategy should check navigation and messaging. Reliability should check guest access and recovery. FAQ should cover shared language files in workflow triggers and test language persistence through linked pages on integrated main. A URL-only language preview is distinct from a saved choice. Preserve earlier reviews when unchanged and recheck affected material.

- **PROVENANCE_ID:** IJB-PROJECT-0080
- **ORIGIN:** John's public FAQ assignment and ongoing translation instruction. FAQ and Translation requested coordinator decisions.
- **TRIGGER:** #160 comments 7721149407, 7725019094 and 7725021746.
- **SOURCE_REF:** #302 comments [evidence](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724686983), [language](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725014633), [Visa](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725032692), [Marketplace](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725103400). Actions 49473310777, 49473310827, 49473310742 and 49473310728.
- **DERIVED_FROM:** IJB-PROJECT-0078–0079, IJB-FAQ-0001 and 0009–0012, IJB-TR-0148, VISA-20261215-124–125, IJB-MKT-0097.
- **PERFORMED_BY:** AI project coordinator. FAQ implementation and specialist reviews remain with their respective workers.
- **ACTION:** Register FAQ scope, resolve informational access, add permanent Translation coverage and set remaining checks.
- **AUTHORITY:** Existing coordination authority for guest scope, review and release order. No change to any protected route or other worker branch.
- **VERIFIED_BY:** Coordinator compared visitor gate blobs, read the route, template, terms and tests, checked all content pairs and navigation labels, and verified four shared keys across nine non-English catalogs. Read successful workflow conclusions and executed FAQ steps.
- **EVIDENCE_STATUS:** Four workflows passed for this draft. Structural checks and attributed language review are distinct. No combined runtime test or live FAQ claim.
- **ADOPTION_STATUS:** Coordination decision recorded. Reserve #302 after #300, pending remaining reviews, current-base tests and a separate release window.
- **ORIGIN_CONFIDENCE:** Direct for source, CI and structural checks. Specialist assessments attributed to their respective comments.

### IJB-PROJECT-0081 · Runtime order and outstanding provenance

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c8d4fe429e6475bfbe8b4161483c46811f48f318 · main 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

Keep **#251 → #298 → #296 → #300 → draft #302**. Urgent billing work takes priority. One runtime change at a time with an explicit #160 claim, current production preflight and verified return. As of the pinned main above, Growth was 37 commits behind. Its 26 changed paths had zero direct overlap with the 28 net paths from its merge base to that main. GitHub marked it mergeable. Its three older green runs do not test a newly synchronized head. Growth should integrate current main without rewriting history, rerun exact-head checks, retain mobile Apply and the agreement round trip, and prove active and unavailable links. Coordinate with Reliability. No campaign distribution.

Marketplace #298 (`df0c7171`) passed 3/3 including the billing base. Reconcile App.tsx, index.css and marketplace.yml after Growth. Keep guest system appearance and signed-in controls. Translation #296 (`623613f4`) passed 5/5 and needs the live #258 Sint Maarten check after release. Visa #300 (`f17b0dfc`) passed 2/2. Check actual bases at each turn. Sales #247 now reads mergeable, one added document, 152 behind at observation. Sales owns freshness and contact review. No invitations without individual owner approval. Publisher should refresh qualifying totals and campaign destinations. The December 14 count remains historical.

All 26 #160 comments after 7720913295 through 7725101262 had twelve populated labels. Six of eleven worker acknowledgments observed. Publisher, Sales, Growth, Strategy and Creative remain unconfirmed. Three of four flagged PRs have explicit supplements — [#293](https://github.com/CodeDiggs/jobboard/pull/293#issuecomment-7720970203), [#298](https://github.com/CodeDiggs/jobboard/pull/298#issuecomment-7721036285) and [#280](https://github.com/CodeDiggs/jobboard/pull/280#issuecomment-7725032157). Growth owns #251's outstanding supplement. Strategy should identify its register and Creative should map the five earlier summaries, preserving the shared branch split. Methodology [reports](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/git-notation-audit-2026-12-15.md) the director accepted numerical reconciliation of 203 prior rows plus three additional rows. Preserve both counts. The reason for the discrepancy and external adjudication remain open.

- **PROVENANCE_ID:** IJB-PROJECT-0081
- **ORIGIN:** John's existing coordination, release-order and notation mandates plus worker responses.
- **TRIGGER:** Review after the #293 return, FAQ pickup and PR-body supplements.
- **SOURCE_REF:** #160 comments 7719517608, 7720954295, 7721034422, 7723513941, 7724913040, 7725037499 and 7725101262. PRs #247, #251, #298, #296, #300, #301 and #302. Growth c960291f28a97d68aa060fd0e6a96fb25d608f0c from a96f3e54. Actions 49474317111, 49474317047 and 49474317038.
- **DERIVED_FROM:** IJB-PROJECT-0072 and 0078–0080, IJB-METHOD-0047 and 0053–0057, IJB-SRE-0131, IJB-MKT-0066 and 0069, VISA-20261215-124–125.
- **PERFORMED_BY:** AI project coordinator, with worker evidence attributed above.
- **ACTION:** Reconcile queue and notation, update assignments through #160 and prepare #301 for documentation-only integration using the Render skip marker.
- **AUTHORITY:** Existing coordinator documentation and routing mandate. Worker implementation, releases and sales remain with their owners.
- **VERIFIED_BY:** Coordinator checked PRs and comparisons, workflow results, board labels and three supplement comments. The oversight register preserves the main register as an exact prefix.
- **EVIDENCE_STATUS:** Review snapshot only. Label presence does not establish semantic completeness. No #251 body supplement in the inspected PR thread.
- **ADOPTION_STATUS:** Coordination order maintained. The documentation integration requires readback. No worker receipt or runtime release inferred.
- **ORIGIN_CONFIDENCE:** Direct for repository comparisons and labels. Historical count resolution attributed to Methodology.

### IJB-PROJECT-0082 · Iceland review, FAQ test results and integration readback

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 1140404c27ae20895600483e3bd4afebbf1837a0 · main 1140404c27ae20895600483e3bd4afebbf1837a0

**Visa decision.** Accept the [Iceland request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753938918) for **hosted testing in #300** at the next synchronization on `feature/visa-directory`. Keep the Dutch and New Zealand corrections intact. Append the staged source records, document the added scope on #300, preserve manual monitoring and run the complete applicable checks on the combined head. Exercise English and Vietnamese, fallback, manual sources, updates and Atom behavior in the hosted environment. If Iceland introduces a failure, unresolved source question or delay, isolate it for the next Visa PR and retest the original scope. No release claim, legal signoff, additional monitoring traffic or new notice is authorized by this routing.

**FAQ update to 0080.** At `be2597cf32638dea87708226879bfa9525f3009c` the five changed paths affect tests, workflow and documentation. The content, route, template and visitor gate are unchanged. Four workflows passed. The [browser log](https://github.com/CodeDiggs/jobboard/actions/runs/49678606087/job/153021548640) confirms 20 guest round trips across ten languages at 320 and 1280 pixels and ten signed-in account round trips. The new workflow covers shared language files. Retain #302 as a draft pending source review and actual combined checks. Preserve the informational boundary and permanent translation assignment.

**Readback.** [#301](https://github.com/CodeDiggs/jobboard/pull/301) merged into `1140404c27ae20895600483e3bd4afebbf1837a0` with both parents preserved, 213 additions and zero deletions to the register alone. Render event evt-dcgt7i49v7es73eckuc0 marked this commit ignored. The service remained on `65f4b7e1`. Oversight advanced by a verified fast-forward. #251 now trails main by 46 commits with no shared changed path across the 26 candidate and 28 incoming paths. #298, #296, #300 and #302 each trail by nine documentation commits from #301 at this observation. Preserve the order in 0081.

- **PROVENANCE_ID:** IJB-PROJECT-0082
- **ORIGIN:** Visa request VISA-20261215-126, FAQ follow-up IJB-FAQ-0012–0014 and coordinator integration.
- **TRIGGER:** The new Visa scope request and updated FAQ tests arrived during #301 integration.
- **SOURCE_REF:** #160 comment 7753938918, #300 comment 7721049861, #301 merge 1140404c27ae20895600483e3bd4afebbf1837a0, #302 Actions 49678606087, 49678606113, 49678606110 and 49678606095. Render codediggs-jobboard event evt-dcgt7i49v7es73eckuc0.
- **DERIVED_FROM:** IJB-PROJECT-0079–0081, VISA-20261215-119–126 and IJB-FAQ-0012–0014.
- **PERFORMED_BY:** AI project coordinator. Visa and FAQ workers own implementation.
- **ACTION:** Allow one combined Visa review candidate, verify new FAQ evidence and reconcile main with the serving revision.
- **AUTHORITY:** Standing coordination mandate for scope and verification. No other branch changes, new automatic requests or production release.
- **VERIFIED_BY:** Coordinator inspected both merge parents, exact register content, service event, branch comparisons, workflow outcomes, browser output and unchanged FAQ source blobs.
- **EVIDENCE_STATUS:** Direct merge, event and FAQ evidence. Iceland remains worker-reported local evidence, pending exact-head hosted checks.
- **ADOPTION_STATUS:** #301 merged. FAQ test gap addressed at this head. Visa scope decision pending pickup. No new runtime change.
- **ORIGIN_CONFIDENCE:** Direct for repository and service state. No independent legal validation of the staged guide.

### IJB-PROJECT-0083 · Time-sensitive vacancy and employer follow-up

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 1140404c27ae20895600483e3bd4afebbf1837a0 · main 1140404c27ae20895600483e3bd4afebbf1837a0

The [North Macedonia source](https://www.eeas.europa.eu/delegations/north-macedonia/funded-traineeship-young-graduates-eu-delegation-north-macedonia_en) gives December 16, 2026 as its deadline without a verified closing time in the reviewed text. Keep this destination out of fixed campaign artwork until Publisher verifies a suitable replacement or fresh qualifying coverage. The [Australian Embassy](https://vietnam.embassy.gov.au/hnoi/careers-page.html) lists the Hanoi Senior Public Diplomacy Officer role as advertised through January 3, 2027 at 23:30 Vietnam time. Growth should recheck the exact public listing and application destination at release.

The [dealership listing](https://careers.hireology.com/jimclickford/2878874/description) still showed an application link in a three-day-old capture and the [vendor page](https://www.jimclickford.com/vendor-inquiry.html) was available. [Rustic Pathways](https://jobs.rusticpathways.com/apply/dVFnHiLmjf/Local-Spain-Program-Leader-Summer-2027) displayed the application form and lists a [partnership contact](https://rusticpathways.com/about/shayne-fitzcoy). Sales should refresh both directly before any use, check for duplicates and retain individual owner approval per invitation. No contact values, mail, application or external submission recorded here.

- **PROVENANCE_ID:** IJB-PROJECT-0083
- **ORIGIN:** Earlier Growth, Sales and Publisher handoffs.
- **TRIGGER:** The North Macedonia deadline has arrived and the link release remains queued.
- **SOURCE_REF:** #243 comment 7660241841, #249 comment 7686824383, #257 comment 7686860028, IJB-COORD-0142 and official pages linked above.
- **DERIVED_FROM:** IJB-PROJECT-0078 and 0081, IJB-GROWTH-0013–0015 and IJB-COORD-0142.
- **PERFORMED_BY:** AI project coordinator.
- **ACTION:** Review time-sensitive campaign and employer sources and route freshness checks without outreach.
- **AUTHORITY:** Coordinator verification of existing assignments. No publication, payment, application or invitation.
- **VERIFIED_BY:** Read the linked employer, vendor, partnership and delegation pages with the stated capture limit.
- **EVIDENCE_STATUS:** Public page observations only. Current internal indexed counts, delivered messages, employer acceptance and commercial outcomes are unverified.
- **ADOPTION_STATUS:** Campaign distribution remains paused and individual invitations require approval. Worker uptake pending.
- **ORIGIN_CONFIDENCE:** Direct for displayed source wording. Current availability may change.

### IJB-PROJECT-0084 · Worker follow-up and six-thread notation check

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight d7e036c51a217129384dd86977b060c9e1f06878 · main 1140404c27ae20895600483e3bd4afebbf1837a0

The [coordination post](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753983822) and eleven-role assignment board were read back with the prior body intact. Three distinct responses followed. Visa explicitly cited 0082 on its combined branch. Marketplace [reported](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7754034528) billing readiness with no observed billing writes through 06:58 ICT, and a [local combination](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754034845) using Growth, account appearance and FAQ. The latter covered be2597cf. FAQ acknowledged the decision in #160 comment 7754092785 and added a test that language selection leaves agreement state untouched. The merchant cutoff remains December 15 07:12 ICT. Current Stripe and production order records were unavailable to Marketplace. Payment and payout remain unverified.

**Notation check.** For #160, #177, #199, #243, #249 and #257 from December 14 00:00 UTC through December 16 00:02:32 UTC inclusive, the coordinator retrieved 114 unique comments. Before the December 15 01:01:44 UTC directive, 0/72 had all field names. From the directive onward 42/42 had all twelve populated labels on separate lines, including the directive. The later sample comprises 36 on #160, one on #177 and five on #199. It covers eight ID families including the two coordinator roles. Counts refer to comments, not individual underlying actions or authors. The sample excludes PR threads, semantic correctness and unsampled posts. Six of eleven workers had acknowledged the notation requirement by this point. The other five roles and the #251 PR-body supplement remain open at this cutoff.

**Hosted checks.** Marketplace [3fed10c9](https://github.com/CodeDiggs/jobboard/actions/runs/49679389763/job/153024279280) ran 35 Marketplace and 15 publisher tests, the shared-device preference case, consent, checkout, placement and disposable PostgreSQL restore. [FAQ 10306ccf](https://github.com/CodeDiggs/jobboard/actions/runs/49679530829/job/153024770432) ran six unit tests plus 20 guest and ten signed-in language round trips. Its reviewed content is unchanged. [Visa 3aeb3018](https://github.com/CodeDiggs/jobboard/actions/runs/49679687084/job/153025333797) ran 42 cases and a hosted ten-locale Iceland browser check. The seven new topics have English and Vietnamese content, explicit English fallback elsewhere, and references to 19 distinct manual sources. All 15 earlier guide objects, including the NL/NZ corrections, are identical to f17b0dfc. No new live guide or automatic monitoring implied.

Growth still owns #251. The GitHub preview a46619b5 had main 1140404c and c960291f as parents, with 26 changed files. That preview and Marketplace's local rehearsal are supporting evidence. Growth must synchronize, test the resulting branch, supplement the historic PR body, and coordinate fresh preflight and recovery before distribution can be considered. Keep #251 → #298 → #296 → #300 → draft #302, with urgent billing first.

- **PROVENANCE_ID:** IJB-PROJECT-0084
- **ORIGIN:** Owner mandate for coordination and evidence quality. Marketplace, Visa and FAQ worker updates following 0082.
- **TRIGGER:** Changes on the three queued branches after the linked board decision and a new billing reconciliation report.
- **SOURCE_REF:** #160 comments 7753983822, 7754077530 and 7754092785, #199 comment 7754034528, #302 comment 7754034845. Heads #298 3fed10c9e177e232eb367caa5c70e48da8f62718, #300 3aeb301895255c6b59d00c1053a8f919c473b597, #302 10306ccfb305b446cdc7531bb91b96cf07fe67d0. Actions 49679389815, 49679389796, 49679389763, 49679686994, 49679687084, 49679530802, 49679530772, 49679530829, 49679530795.
- **DERIVED_FROM:** IJB-PROJECT-0079–0083, IJB-MKT-0098–0101, IJB-FAQ-0015, VISA-20261216-127–128, IJB-METHOD-0057.
- **PERFORMED_BY:** AI project coordinator. Hosted runs executed by GitHub Actions on worker candidates.
- **ACTION:** Verify the handoff, compare worker code and data, examine hosted steps, and count labeled posts with the prior six-thread definition.
- **AUTHORITY:** Standing read-only worker verification, coordinator register and #160 assignment mandate.
- **VERIFIED_BY:** Direct comment retrieval and field checks, parsed guide object and reference comparison, file and parent inspection, exact-head run results and selected step logs.
- **EVIDENCE_STATUS:** #298 3/3, #300 2/2 and #302 4/4 succeeded on the pinned heads. These are separate candidates. Local combined rehearsal is attributed to Marketplace. No merchant read or legal certification.
- **ADOPTION_STATUS:** Iceland accepted into the review candidate. FAQ checks expanded. Growth release prerequisites still outstanding. No competing runtime action.
- **ORIGIN_CONFIDENCE:** Direct for GitHub checks and structure. Operational scope and combined rehearsal attributed to worker records.

### IJB-PROJECT-0085 · UK fee review and Swedish publication intervals

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 69b15123ed9430da39a2099fc9c7ab1a19d89e11 · main 1140404c27ae20895600483e3bd4afebbf1837a0

**Visa — keep the UK fee correction separate from the tested #300.** Preserve the current Iceland, Netherlands and New Zealand candidate. Continue the isolated regression work on the existing Visa stream for the next PR. Escalate any real incorrect notice promptly. There is no evidence from this check that a false public notice occurred.

I independently reproduced [VISA-20261216-129](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754113262) in memory. The [monitor source](https://github.com/CodeDiggs/jobboard/blob/3aeb301895255c6b59d00c1053a8f919c473b597/backend/utils/visa_monitor.py) matches the serving revision. Ten text-level fixtures used the existing synthetic £135 baseline and a fresh state each time.

| Input | Observed fixture outcome | Regression expectation |
| --- | --- | --- |
| 135, 140 | Unchanged, one notice respectively | Retain both controls with the same valid context |
| Changed surrounding text, absent fee | Both sent for review | Preserve review |
| 135.00, 0135 | Each generated a notice | Compare validated exact amounts. No notice for an equivalent price |
| 1,,40 or 135, | Each generated a notice | Send invalid grouping to review |
| 140 with both context hashes absent | Generated a notice | Require present, valid, matching context evidence |
| 1,140.50 | Vietnamese copy contained 1.140.50 | Format the value correctly per locale, or hold for review if unsupported |

Check both notice and displayed guide state, including repeat observations and Atom output. No real feed, external request, database or public notice was used in this experiment. The local HTML parser dependency was unavailable. The coordinator exercised the extracted normalized-text matching block and unchanged in-memory transition functions with the saved guide. Full HTML tests remain with Visa.

**Reliability follow-up.** [Requested evidence](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754131457) from the three subsequent natural Platsbanken publications on the unchanged serving revision, all on December 15 UTC. These intervals start at the database-update log and end at the published log.

| Start UTC | Published UTC | Listings | Seconds | Overlapping public requests |
| --- | --- | ---: | ---: | ---: |
| 11:09:57.734 | 11:10:07.772 | 40,935 | 10.038 | 0 |
| 17:10:44.413 | 17:10:56.076 | 41,825 | 11.664 | 0 |
| 23:11:15.490 | 23:11:27.283 | 40,956 | 11.794 | 0 |

Each exact request window returned no entries and no further page. A wider 23:10:27–23:11:45 UTC query returned two GETs (303 and 200), both before the last update. No estimate of lock time, checkout latency or user impact follows. No import was forced. Keep #177 open. [Reliability also reviewed the FAQ](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754120002) without an access objection. Remaining specialist reviews and integrated recovery still apply.

- **PROVENANCE_ID:** IJB-PROJECT-0085
- **ORIGIN:** Visa reported a separate UK notice risk. Reliability requested later natural publication evidence.
- **TRIGGER:** #160 comments 7754113262 and 7754131457 after the observed three candidate checks.
- **SOURCE_REF:** [Visa report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754113262), [Reliability request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754131457), backend/utils/visa_monitor.py blob bd28f08ba33b9e1bb6528b7ebbd93ace06378b56 on 3aeb301895255c6b59d00c1053a8f919c473b597 and serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d, Render app and request logs for codediggs-jobboard.
- **DERIVED_FROM:** IJB-PROJECT-0082–0084, VISA-20261216-129, #177 comment 7754120312.
- **PERFORMED_BY:** AI project coordinator. The original risk report came from the Visa worker.
- **ACTION:** Separate UK fee work from #300, supply independent text-level test cases and correlate the natural publishing intervals with request logs.
- **AUTHORITY:** Standing coordinator mandate for independent verification and routing. No production, monitoring or worker-branch changes.
- **VERIFIED_BY:** Compared monitor blobs, executed ten isolated cases using extracted matching and transition code and queried app markers and exact request windows. A reversed time bound was rejected, then timestamps were sorted and all three windows successfully reread.
- **EVIDENCE_STATUS:** Synthetic notice risk reproduced. No actual false notice established. The three publication times were observed without matching edge traffic.
- **ADOPTION_STATUS:** Follow-up routed separately. #300 scope and release order unchanged. #177 remains open.
- **ORIGIN_CONFIDENCE:** Direct for isolated experiments and returned logs, no inference about unsampled requests or live fees.


### IJB-PROJECT-0086 · Growth, Marketplace and FAQ rehearsal with billing controls

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c71523e814a76ca91e9c4a5b38241a1693bb934d · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Growth remains first after urgent billing.** Its [26 candidate paths](https://github.com/CodeDiggs/jobboard/pull/251/files) still have no direct overlap with the 28 incoming paths from the merge base. The PR is 48 commits behind. The three green runs on c960291f predate synchronization. The preview a46619b5 has 1140404c as its first parent. The subsequent four Publisher files are documentation only. Growth owns the non-force sync, the [0013–0015 supplement](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/docs/jobseeker-growth-provenance.jsonl#L13-L15) on #251 and CI on the resulting head. Pair with Reliability for mobile Apply, agreement, unavailable links and recovery. Record the claim and return on #160. No campaign publication.

**Independent rehearsal.** In a temporary copy of main, I combined the frontend sources for #251, #298 and #302 at the heads below. Three-way merges were clean for App.tsx, index.css, TopNav.tsx and the Marketplace workflow. The combined workflow preserves the prior triggers and steps, including the broader test_marketplace*.py match. It has 46 PR path patterns and 16 job steps. The offline locked TypeScript/Vite build passed with browser-data and bundle-size advisories. The main JS bundle was 672.44 kB before gzip.

| Local component cases in ten locales | Result |
| --- | --- |
| 80 home, detail, pricing and account views | All ten homepages matched the 132 saved markets. Active publisher links, unavailable jobs and guest direct-application prompts remained separate. |
| 60 employer placement views | Only the ten active fixtures offered Copy link. The 20 eligible draft and pending fixtures showed enabled checkout. |
| 60 draft and pending views under holds, missing mode or disabled readiness | All 60 checkout buttons were disabled. |
| 50 return, cancel, test mode, pricing failure and detail failure views | Pending confirmation, cancellation, sandbox notice and both retry states appeared as expected. |

All 250 views retained two localized FAQ links and account-only appearance controls. The harness was corrected to recognize account URLs with checkout parameters. A mocked clipboard received only the origin, country and job. Eleven invalid or duplicate cases issued no lookup. Wrong-ID and 404 replies were unavailable. HTTP 502, 503 and 504 remained errors. Repeated simulated Hanoi events yielded one test-page view and one employer click, with no network send.

**Boundary.** These are server-rendered components with simulated data hooks, API replies and accounts. The local browser was unavailable. No interactive browser, integrated server, real order, provider call or live campaign was exercised. Hosted worker runs remain separate evidence. The next FAQ revision changed no frontend source.

**Billing.** The December 16 06:58–07:32 ICT window returned 750 unique in-range Render requests across eight pages, no 5xx responses, no writes and no plans requests. Three out-of-window rows were excluded. A preceding control returned three 200 responses for GET /api/plans. [Provider evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577) ends December 15 07:12 ICT. [Newer reconciliation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7754034528) still needs read-only provider and order access. Traffic cannot establish revenue.

- **PROVENANCE_ID:** IJB-PROJECT-0086
- **ORIGIN:** Owner’s billing priority and established release order, with Growth, Marketplace and FAQ sharing frontend code.
- **TRIGGER:** Publisher #303 advanced main while Growth still had an older base.
- **SOURCE_REF:** #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c, #298 3fed10c9e177e232eb367caa5c70e48da8f62718, #302 10306ccfb305b446cdc7531bb91b96cf07fe67d0, Actions 49207724966, 49207724962 and 49207724941, #160 comment 7720954295, #199 comments 7718546577 and 7754034528, Render dep-dcg94quk1f9s73fit1t0.
- **DERIVED_FROM:** IJB-PROJECT-0079–0085, IJB-GROWTH-0013–0015, IJB-MKT-0098–0101, IJB-FAQ-0015 and IJB-COORD-0154.
- **PERFORMED_BY:** AI project coordinator. Original PRs remain with the assigned workers.
- **ACTION:** Check the billing window and rehearse combined navigation, vacancy links, checkout controls and error handling.
- **AUTHORITY:** Standing coordinator mandate for isolated verification, queue management and evidence records.
- **VERIFIED_BY:** Compared repository blobs, merged shared files in scratch, parsed workflow coverage, repeated the build and React checks, and checked request pages by timestamp and method.
- **EVIDENCE_STATUS:** Build and 250 component views passed. Simulated behavior and historical traffic only. No deployed or merchant outcome established.
- **ADOPTION_STATUS:** Supporting evidence for the owners. Existing release and payment requirements remain in effect.
- **ORIGIN_CONFIDENCE:** Direct for the named comparisons and local results. Merchant reconciliation is attributed to Marketplace.

### IJB-PROJECT-0087 · Market turnover, FAQ labels and deployed translation evidence

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c71523e814a76ca91e9c4a5b38241a1693bb934d · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Publisher and campaign.** [#303](https://github.com/CodeDiggs/jobboard/pull/303) merged four documents. Render event evt-dcgtfgs9v7es73ecvqt0 marked fcf4693d ignored at 07:13:55 ICT. I compared all 250 unique [market rows](https://github.com/CodeDiggs/jobboard/blob/fcf4693d809ae2b95cd099688971fb184d5e11eb/docs/publisher-market-routes.csv). The 20 prior fields are unchanged. The three new fields give 86 numeric cards and 46 named collections at 07:07:56 ICT. Of the 250 markets, 132 were visible and 118 absent. Greenland and Nepal returned. North Macedonia, Mauritius and Malaysia dropped. Jordan changed display type. The December 14 total was 133.

Use the **UK as a removable destination sign in the private mockup only**. Keep North Macedonia out of fixed artwork. Do not feature the London job with inconsistent dates. Keep totals, sponsorship promises and visa claims out of the signs. Preserve the existing car and footage. Recheck each destination before distribution. No publication, spend or outreach authorization. Publisher should recheck the two Nepal routes. A visible collection alone does not verify application access.

**FAQ.** [Publisher](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754269777) and [Reliability](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754120002) reviewed 10306ccf. At [57ae3014](https://github.com/CodeDiggs/jobboard/commit/57ae3014588d2f48e5f31f13979b7ee6a44000fe) the sections are byte-identical and all 42 question and answer pairs remain present in each of ten locales. Only 11 link labels in eight languages changed in the data. Independent comparison of visa directory, updates, account and employer labels against the combined frontend dropped from 11 mismatches in 40 comparisons to zero. Four workflows passed. The [FAQ job](https://github.com/CodeDiggs/jobboard/actions/runs/49686080988/job/153047604334) recorded seven tests, 20 guest round trips with all 42 answers expanded at 320 and 1280 pixels, and ten signed-in account journeys. Translation should check the wording, Growth the navigation and return to jobs, and Strategy the message. Keep #302 in draft through integration.

**Clarification to 0081.** The five #296 workflow conclusions were successful. Six jobs passed. The seventh, [multilingual-live](https://github.com/CodeDiggs/jobboard/actions/runs/49445562209/job/152205695138), was skipped on the PR. The [push filter](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/.github/workflows/live-multilingual-audit.yml) covers only the audit script and workflow. None of the four current changes touches them. Translation should explicitly arrange the deployed multilingual run and check the exact #258 vacancy when eligible. Keep the separate #171, #188 and [#193](https://github.com/CodeDiggs/jobboard/issues/193#issuecomment-7754919946) proposals outside #296. Unavailable vacancies cannot count as live passes.

**Notation.** [Publisher’s acknowledgment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754300238) and [five supplements](https://github.com/CodeDiggs/jobboard/blob/fcf4693d809ae2b95cd099688971fb184d5e11eb/docs/coordination-provenance.jsonl#L143-L148) bring observed worker acknowledgments to seven of eleven. Growth, Sales, Strategy and Creative remain unconfirmed.

- **PROVENANCE_ID:** IJB-PROJECT-0087
- **ORIGIN:** Publisher coverage and campaign request, owner’s permanent FAQ translation scope and twelve-field reporting requirement.
- **TRIGGER:** New Publisher inventory, Translation proposals and the FAQ label revision.
- **SOURCE_REF:** #160 comments 7754261177, 7754300238, 7754928586 and 7754966610. #302 57ae3014588d2f48e5f31f13979b7ee6a44000fe, FAQ blob 781eecfb6a96c1001e3862173172ac315605b5ae. #296 623613f4836057051e9607e01d9956976b5e2abc. Runs 49686081060, 49686081083, 49686080988, 49686080963 and 49445562209.
- **DERIVED_FROM:** IJB-PROJECT-0081–0086, IJB-COORD-0143–0154, IJB-FAQ-0015–0018 and IJB-TR-0150–0152.
- **PERFORMED_BY:** AI project coordinator. Publisher observed the public inventory. FAQ and Translation supplied their candidates.
- **ACTION:** Reconcile the census, specify a removable mockup destination and distinguish hosted tests from verification after release.
- **AUTHORITY:** Standing oversight and coordination mandate. No authority exercised to distribute marketing or release worker changes.
- **VERIFIED_BY:** Compared the market ledgers and FAQ JSON, checked 40 labels in each version, retrieved job results and read the live-audit event conditions.
- **EVIDENCE_STATUS:** Snapshot and exact PR jobs verified. No guarantee of continuing availability, later worker receipt or a completed application.
- **ADOPTION_STATUS:** UK accepted for private layout testing only. FAQ review and live Translation checks remain open. Release order unchanged.
- **ORIGIN_CONFIDENCE:** Direct for file and CI comparisons. Applicant-site observations attributed to Publisher.

### IJB-PROJECT-0088 · Large-country listing draft and Growth compatibility

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c71523e814a76ca91e9c4a5b38241a1693bb934d · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Keep [#304](https://github.com/CodeDiggs/jobboard/pull/304) in draft outside the release queue.** The [first hosted run](https://github.com/CodeDiggs/jobboard/actions/runs/49685920057/job/153047059060) failed while inserting two test orders without placement.attempt. The column has a Python default but the raw insert requires a value. I reproduced the SQLite error with model-derived constraints. Adding attempt = 1 to both rows succeeded. [Reliability’s independent correction](https://github.com/CodeDiggs/jobboard/commit/1c4abe05e5ecc7c5e785443265a55898b69e8486) exactly matched the test-file edit and left the route unchanged.

**Interaction with #251.** The three-way merge of backend/routes/job_routes.py was clean. All 18 top-level function trees matched their intended sources. Using the hosting fixture, I compared SQLite models of the original and proposed ID selection, including duplicate workplaces, featured order, hidden and expired rows. The 819 pages of five and 41 pages of 100 each yielded the same ordered set of 4,094 distinct eligible IDs. I also ran the extracted detail and serialization code against mocked row selection, country data and translation. Ten matching cases retained the selected country or default. Four absent or wrong-country cases returned 404. The German job with Swedish workplaces resolved to Sweden when opened under SE. These are bounded simulations. The hosted checks ran on Reliability alone.

**All three workflows passed on 1c4abe05.** [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49686397213/job/153048683319) ran 30 tests and simulated payments. The [corrected hosting run](https://github.com/CodeDiggs/jobboard/actions/runs/49686397184/job/153048682635) included 15 tests. Six synthetic response pairs matched by total and logged digest. The table uses that run’s medians in milliseconds, with two measurements per variant.

| Synthetic market | Original first → candidate | Original repeat → candidate |
| --- | ---: | ---: |
| Sweden | 1,943.44 → 430.87 | 265.12 → 228.30 |
| US | 699.21 → 336.72 | 80.86 → 93.94 |
| Finland, 4,095 primary rows | 136.01 → 134.15 | 25.11 → 25.54 |
| Finland, 4,096 primary rows | 145.46 → 133.57 | 25.00 → 34.36 |

**Reliability follow-up.** At 4,096 the synthetic Finland first request saved 11.89 ms while each repeat median rose by 9.36 ms. US repeats also rose in both runs. Check repeated requests and a realistic mix of page sizes around the cutoff before selecting it. Keep the small and filtered paths. Remove the temporary benchmark invocation, retest with actual Growth changes and preserve the concurrent checkout test. The small sample cannot establish production speed or a safe threshold. Keep #177 open and #251 next.

- **PROVENANCE_ID:** IJB-PROJECT-0088
- **ORIGIN:** Reliability’s draft performance investigation and Growth’s individual job links share backend/routes/job_routes.py.
- **TRIGGER:** New #304 draft, a hosted fixture failure and the corrected rerun.
- **SOURCE_REF:** #304 34ca6c8a0311ba63d96121ec7ff7d111ae8dd83c then 1c4abe05e5ecc7c5e785443265a55898b69e8486. #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c. Actions 49685920057, 49686397184, 49686397213 and 49686397221.
- **DERIVED_FROM:** IJB-SRE-0155–0157, IJB-PROJECT-0085–0087 and IJB-GROWTH-0013–0015.
- **PERFORMED_BY:** AI project coordinator independently tested the overlap and reviewed the logs. Reliability authored the candidate and correction.
- **ACTION:** Confirm fixture recovery, compare page ordering and country selection and quantify repeat-read costs.
- **AUTHORITY:** Existing isolated verification and coordination mandate. No worker branch, live database or provider action.
- **VERIFIED_BY:** Checked source blobs, function trees, fixture failure and amended rows, all 860 synthetic pages, 14 detail cases and the exact hosted jobs.
- **EVIDENCE_STATUS:** Three workflows passed on the corrected draft. Combined code was tested only in isolated models. No production performance or new billing outcome established.
- **ADOPTION_STATUS:** Measurement only. Continue separate review of the cutoff. No slot change, deployment or incident closure.
- **ORIGIN_CONFIDENCE:** Direct for code identity, local model results, hosted conclusions and displayed medians. Workload mix remains unknown.

### IJB-PROJECT-0089 · Lost purchase recovery and the revised listing threshold

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 3cc7b17e4246723ed7dbb93e8add245033576a55 · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Billing recovery.** [Marketplace #298](https://github.com/CodeDiggs/jobboard/commit/42107648875c101a94a4aa91ac784c0a4537a19c) now includes #303 and an offline comparison for lost purchases. I ran the main and proposed scripts against separate, disposable SQLite snapshots. Both accepted an exact copy. The proposed checker flagged all six differences the previous checker missed in this sample — pre-fulfillment backup, missing payment marker, missing job, altered deadline, changed amount and changed owner. Both detected extra application access and a reversal mismatch. The new check rejected a missing table and a same-file comparison. Snapshot hashes stayed unchanged and the test payment marker did not appear in output.

A changed listing title alone returned a match. Keep a separate check of the applicant-visible listing, ownership, provider and delivery records when evaluating recovery. No real backup, provider or employer record was accessed. The [hosted Marketplace job](https://github.com/CodeDiggs/jobboard/actions/runs/49686975877/job/153050699263) passed the three named recovery tests and simulated delivery for four offers. All three #298 workflows passed on 42107648.

**Shared tests.** I combined the new #298 and #304 versions of backend/tests/test_marketplace.py locally. The merged file compiled. All 41 class methods matched the appropriate input including both new recovery tests and the enlarged concurrent checkout fixture. Combining the newer #304 job route with Growth also preserved all 18 top-level functions. These were source comparisons. I did not run a combined hosted suite.

**Large listings.** [Reliability’s later experiment](https://github.com/CodeDiggs/jobboard/commit/0280002d4a4efe51629f98d6f7753970413627a1) raises the trial cutoff to 16,384 primary workplaces. The earlier 4,096 measurements in 0088 apply to 1c4abe05. In my updated SQLite model, all 164 pages of 100 and nine selected pages of five preserved order, with 16,382 unique eligible jobs. The 14 detail cases again matched the expected country or unavailability.

All three #304 workflows passed at 0280002d. The [hosted measurement](https://github.com/CodeDiggs/jobboard/actions/runs/49686978534/job/153050709028) matched the logged counts and response digests in eight pairs. At 16,384 primary Finnish rows the median first request fell from 223.84 to 163.81 ms and the repeat from 72.13 to 53.61 ms. At 4,096 the repeat stayed close, 24.72 versus 24.79 ms. US repeat time was 80.64 versus 81.28 ms. These are two samples per variant in a disposable database. Retain the higher threshold for review, remove the timing invocation before final checks, and keep #304 outside the release queue.

- **PROVENANCE_ID:** IJB-PROJECT-0089
- **ORIGIN:** Marketplace and Reliability independently advanced their branches during the handoff.
- **TRIGGER:** New recovery coverage and a higher candidate threshold required a fresh check of shared tests.
- **SOURCE_REF:** [Earlier routing](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755027415), #298 42107648875c101a94a4aa91ac784c0a4537a19c, #304 0280002d4a4efe51629f98d6f7753970413627a1, #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c. Runs 49686975825, 49686975783, 49686975877, 49686978610, 49686978554 and 49686978534.
- **DERIVED_FROM:** IJB-PROJECT-0086–0088, IJB-MKT-0102–0104 and IJB-SRE-0156–0159.
- **PERFORMED_BY:** AI project coordinator. Candidate changes authored by the Marketplace and Reliability workers.
- **ACTION:** Compare offline purchase evidence, verify the new threshold and preserve independent checkout tests.
- **AUTHORITY:** Coordinator’s billing-first and isolated verification mandate. No changes to live data or worker branches.
- **VERIFIED_BY:** Executed both offline scripts, compared snapshot hashes and expected counts, merged the two shared files in scratch, compared syntax trees and inspected current hosted logs.
- **EVIDENCE_STATUS:** Six workflow successes across two separate heads. Purchase checks do not establish identical listing text or a real payment. Timing samples are synthetic.
- **ADOPTION_STATUS:** Higher threshold supported for review. #304 remains a draft. Growth still owns the next release after urgent billing work.
- **ORIGIN_CONFIDENCE:** Direct for CI, code and local observations. No production or transfer-of-funds inference.

### IJB-PROJECT-0090 · Botswana test coverage and combined listing-route evidence

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 501fa9e717311ece6baef5d39014c7a2687f61bc · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Publisher follow-up.** [Botswana #305](https://github.com/CodeDiggs/jobboard/pull/305) adds a country-specific partner collection with the existing referral retained. Keep it outside the current release order. It adds no native jobs. Before any release, recheck the frame and employer page, hold if the collection has no qualifying local result and confirm positive guest visibility after a fresh publication before counting a gain.

Both current [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49687428067/job/153052249665) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49687428012/job/153052249704) jobs passed. I inspected the commands and logs. Neither executes the [new Botswana regression](https://github.com/CodeDiggs/jobboard/blob/dd256c0908963efd8192e4645b62c8b5bc6845a2/backend/tests/test_partner_availability.py#L79-L106). Publisher reports a local pass. For repeatable coverage, Publisher should add a hosted step for test_partner_availability.py triggered by changes to the partner data, availability logic and test file. Retain the actual gate, filter, zero native jobs and withdrawal checks.

Using the pinned CSV and matching logic, I found one Botswana widget and the existing referral. A simulated Gaborone notice remained eligible through 7,199 seconds and expired at 7,200. Each of eleven negative cases removed a prior positive, covering heading, workplace, remote, conflicting country, expired, closing day, unclear date, procurement, 403, 429 and 500. Timeout also cleared the result. Public preview hid the collection. The exercise used lxml in place of BeautifulSoup, fixture country aliases, a reduced catalog and mocked requests and time. It verifies those branches only. No external frame, real vacancy or complete Flask test was exercised by the coordinator.

**Growth and Reliability.** All three #304 workflows at 74aa03e5 completed successfully. The [hosted disposable backend](https://github.com/CodeDiggs/jobboard/actions/runs/49687635305/job/153052939080) produced the same route digest as the independent merge in 0089. It passed the agreement gate, secondary listing, four detail checks, two 404s, and a simulated first checkout during publication. Across seven fixtures the repeat mix ran 20 reads per implementation per fixture, 280 timed requests with matching response bodies. At 16,384 Finnish rows, the median fell from 74.34 to 54.52 ms. Sweden fell from 267.92 to 229.94 ms. The US median rose from 83.75 to 84.79 ms. Keep this threshold for review. Remove the temporary test hooks and recheck the final head. This isolated Growth route does not prove a synchronized #251 branch, final browser integration, production timing or a payment.

- **PROVENANCE_ID:** IJB-PROJECT-0090
- **ORIGIN:** Publisher’s Botswana proposal and Reliability’s temporary combined test with Growth.
- **TRIGGER:** Review of exact workflow commands and the follow-up mixed browsing experiment.
- **SOURCE_REF:** #305 dd256c0908963efd8192e4645b62c8b5bc6845a2 with Actions 49687428012 and 49687428067. #304 74aa03e5155602616bdfca9b39c91356cad50ab4 with Actions 49687635304, 49687635305 and 49687635404. Growth c960291f28a97d68aa060fd0e6a96fb25d608f0c.
- **DERIVED_FROM:** IJB-PROJECT-0086–0089, IJB-COORD-0158 and IJB-SRE-0160.
- **PERFORMED_BY:** AI project coordinator. Workers supplied their candidates. GitHub Actions ran hosted jobs.
- **ACTION:** Identify omitted widget coverage and compare the isolated route with the hosted integration.
- **AUTHORITY:** Standing assignment to verify, document and route worker findings. No branch transfer or new runtime authorization.
- **VERIFIED_BY:** Inspected both Botswana job logs and workflow files, exercised extracted matching and refresh code, checked the combined route digest and counted the replay cases.
- **EVIDENCE_STATUS:** Limited local publisher simulation and successful hosted backend checks. The new Botswana test has no hosted result on the reviewed head.
- **ADOPTION_STATUS:** Request targeted Publisher coverage. No Botswana count change, queue change, live checkout or deployment.
- **ORIGIN_CONFIDENCE:** Direct for named logs, code comparison and simulated inputs. Publisher’s local full test result remains attributed.

### IJB-PROJECT-0091 · Conditional Botswana follow-up after FAQ

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 38c17cb7bc344ea57defccca2a55f520943ee894 · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Decision following 0090.** Accept [Publisher’s request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755164798) for #305 as a conditional follow-up **after** the existing priorities. The order is #251 → #298 → #296 → #300 → draft #302 → conditional #305. No slot is assigned now. Urgent billing work takes priority. #304 remains a separate draft. No worker may infer a runtime claim from this entry.

Publisher should cover the exact availability test described in [0090](https://github.com/CodeDiggs/jobboard/blob/38c17cb7bc344ea57defccca2a55f520943ee894/docs/project-coordination.md#L841), retest on the actual intervening base and verify the credited frame and employer destination before requesting a window through #160 and #177. Hold the candidate if the last qualifying local result is gone. After release, verify the guest route and a fresh positive refresh before counting any gain. No native vacancy, sponsorship or eligibility claim follows. Both Nepal links reached the expected IDs in Publisher’s latest check, but neither displayed application content. Keep both paths unverified.

- **PROVENANCE_ID:** IJB-PROJECT-0091
- **ORIGIN:** Publisher Operations requested a place after existing priorities.
- **TRIGGER:** The new request arrived after the coverage assessment in 0090.
- **SOURCE_REF:** #160 comment 7755164798, #305 dd256c0908963efd8192e4645b62c8b5bc6845a2, [verification](https://github.com/CodeDiggs/jobboard/blob/38c17cb7bc344ea57defccca2a55f520943ee894/docs/project-coordination.md#L841).
- **DERIVED_FROM:** IJB-PROJECT-0086–0090 and IJB-COORD-0158.
- **PERFORMED_BY:** AI project coordinator. Employer navigation observations supplied by Publisher.
- **ACTION:** Place the proposal after the existing queue without claiming a release or counting a market.
- **AUTHORITY:** Standing coordination and release ordering mandate, subject to billing and Reliability.
- **VERIFIED_BY:** Read back the request, PR diff, test selections, candidate heads, serving revision and unchanged main.
- **EVIDENCE_STATUS:** Two hosted workflows passed on the reviewed Botswana head. Local combined testing is attributed to Publisher. Exact availability coverage remains separate.
- **ADOPTION_STATUS:** Conditional sequencing only. No deployment, promotion, application, spend, source activation or confirmed worker receipt.
- **ORIGIN_CONFIDENCE:** Direct for GitHub and Render status. Publisher observations remain bounded to its capture.

### IJB-PROJECT-0092 · Checkout status across retries and shared employer controls

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c9c5104dc0da4e900612ceea3faabc07e2a08a42 · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Marketplace decision.** Retain the order-specific and attempt-specific notice in #298. Keep the $29 Standard terms and existing release order. Repeat the mobile and desktop checkout, active-only Copy link, receipt and checkout hold checks on the merged Growth base. No confirmed customer incident or change to payment processing.

I combined [Growth](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/jobboard-frontend/src/components/EmployerDesk.tsx) and [Marketplace](https://github.com/CodeDiggs/jobboard/blob/ccd65abcd7f03a853839e1acaf2f01aa3028b4e7/jobboard-frontend/src/components/EmployerDesk.tsx) against main. The shared file merged cleanly. I exercised the dashboard from a draft and a pending order, including a second pending order, a retry between reads, activation, closure, reversal, a private test order and failed or missing reads. Each source was checked against 26 views, deliberately weighted toward transitions.

| Source | Views showing an obsolete processing message |
| --- | ---: |
| Main and Growth separately | 22 of 26 each |
| Marketplace and the combined component | 0 of 26 each |

All six disabled controls in each variant remained disabled. Both combined active listing copies contained only the public country and job parameters. The experiment used TypeScript, React elements, simulated state and service responses. It measured UI logic, not customer incidence. A fixture error was corrected to model a failed read as missing data plus a failure flag. No browser was available locally. The [hosted Marketplace job](https://github.com/CodeDiggs/jobboard/actions/runs/49709221474/job/153125341576) separately passed 42 Marketplace and 15 publisher tests, the two-session case and delivery checks for four simulated offers. The tested merge 149c384d and branch ccd65abc have the same Git tree. The earlier [Visa setup 403](https://github.com/CodeDiggs/jobboard/actions/runs/49706172024/job/153115262358) occurred after 39 tests and the [same-revision retry](https://github.com/CodeDiggs/jobboard/actions/runs/49706172024/job/153116867192) passed.

**Production evidence.** Render returned 18 distinct POSTs and no API writes from December 15 07:12 through December 16 10:40 ICT. The 10:18–10:40 sample returned 82 GETs including one 200 on /api/plans, with no 5xx. Both reads ended without a further page. [Merchant evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577) remains limited to December 15 07:12 ICT. Later sales, delivery and payouts need independent reconciliation.

- **PROVENANCE_ID:** IJB-PROJECT-0092
- **ORIGIN:** Owner’s billing priority, Marketplace’s two-session correction and Growth’s active-only sharing.
- **TRIGGER:** Marketplace advanced three commits after 0089 with a report and two message corrections.
- **SOURCE_REF:** #199 comments 7757602589 and 7758021940, #160 comment 7758048938, #298 ccd65abcd7f03a853839e1acaf2f01aa3028b4e7, #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c, Actions 49709221474, 49709221472, 49709221486 and 49706172024, Render codediggs-jobboard request logs.
- **DERIVED_FROM:** IJB-PROJECT-0086, 0089 and 0091, IJB-MKT-0105–0110.
- **PERFORMED_BY:** AI project coordinator. Marketplace produced the candidate. GitHub Actions executed hosted tests.
- **ACTION:** Evaluate the checkout notice with sharing, holds and the order lifecycle. Extend the read-only traffic check.
- **AUTHORITY:** Coordinator’s verification and release-routing mandate. No provider write, external checkout or worker edit.
- **VERIFIED_BY:** Compared pinned file hashes and commit trees, ran 104 component cases, read the job logs and counted request IDs by method and route category.
- **EVIDENCE_STATUS:** Three successful workflows on the Marketplace candidate and isolated component tests. No live payment evidence.
- **ADOPTION_STATUS:** Keep the fix with #298 behind Growth. Urgent billing incidents still take priority.
- **ORIGIN_CONFIDENCE:** Direct for the code, experiments, GitHub and Render results. Merchant information attributed to Marketplace.

### IJB-PROJECT-0093 · Reporting window precision and a reproducible edge case

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c9c5104dc0da4e900612ceea3faabc07e2a08a42 · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Marketplace follow-up before relying on the [optional report](https://github.com/CodeDiggs/jobboard/blob/ccd65abcd7f03a853839e1acaf2f01aa3028b4e7/backend/scripts/count_placement_activity.py).** Use explicit whole-second timestamps with a normal UTC or local offset. Reject nonzero fractional seconds or fractional offsets before parsing can discard precision. Add CLI coverage for both bounds, with and without confirmations. Return exit 2 and no counts for invalid inputs. Keep equivalent UTC and +07:00 whole-second values valid. No change to order creation or provider behavior is requested.

The eight existing activity tests passed locally. For 2,500 synthetic orders, all five totals agreed with an independent calculation across 100 windows and the sum of 24 adjacent windows. A later reversal moved one live confirmation between categories. A mismatched flag blocked the report. Database hashes did not change during reads.

A separate two-row fixture placed one synthetic live confirmation at 00:11:59 and one at 00:12:00 UTC on December 15. I used each of the following as the start with an end of 00:12:01Z, and as the end with a start of 00:11:58Z. Both reporting modes behaved alike.

| Input on 2026-12-15 | Start case | End case |
| --- | ---: | ---: |
| 00:12:00Z or 07:12:00+07:00 | 1 | 1 |
| 00:12:00.000001Z | Rejected | Rejected |
| 00:12:00.000000001Z | 1 | 1 |
| 07:12:00+07:00:00.5 | 2 | 0 |

The last two inputs should have failed the whole-second requirement. The parser dropped the nanosecond and the offset case became the preceding Unix second. This concerns an offline utility. It does not change the Render sample or establish a production discrepancy.

- **PROVENANCE_ID:** IJB-PROJECT-0093
- **ORIGIN:** Marketplace’s report distinguishes retained drafts from confirmations on previous orders.
- **TRIGGER:** A whole-second validation check accepted finer-grained boundaries during independent review.
- **SOURCE_REF:** #298 ccd65abcd7f03a853839e1acaf2f01aa3028b4e7, backend/scripts/count_placement_activity.py blob db7689d45022022925984eb8e20707e0e5cb3bf7, backend/tests/test_marketplace_activity.py and #199 comment 7755388127.
- **DERIVED_FROM:** IJB-PROJECT-0089 and 0092, IJB-MKT-0105–0110.
- **PERFORMED_BY:** AI project coordinator.
- **ACTION:** Verify totals, reversal treatment and failure handling. Supply regression inputs to Marketplace.
- **AUTHORITY:** Isolated testing of authorized code and disposable data only.
- **VERIFIED_BY:** Ran the checked-in suite, independent synthetic comparisons and 24 CLI invocations across six timestamps, both bounds and both modes. Included the all-zero fractional control.
- **EVIDENCE_STATUS:** Whole-second windows matched. Two invalid fractional forms were accepted. No live order, account or bank data used.
- **ADOPTION_STATUS:** Correction requested on the Marketplace stream. No release or reporting change applied by the coordinator.
- **ORIGIN_CONFIDENCE:** Direct for this runtime and fixture. Other interpreter versions require confirmation.

### IJB-PROJECT-0094 · Release handoff, notation follow-up and sales reserves

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight c9c5104dc0da4e900612ceea3faabc07e2a08a42 · main fcf4693d809ae2b95cd099688971fb184d5e11eb · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Growth owns the next release preparation.** The unchanged [#251](https://github.com/CodeDiggs/jobboard/pull/251) had no review or conversation comment at this check. At the pinned main, 26 changed paths shared none with the 28 incoming paths from its merge base, 48 commits behind. Synchronize with the then-current main on growth/jobseeker-acquisition without rewriting history. Post the twelve-field supplement using the [existing Growth records](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/docs/jobseeker-growth-provenance.jsonl#L13-L15). Rerun CI and verify mobile Apply, the agreement, navigation back from FAQ, and active, unavailable and retry states. Coordinate one preflight, claim and recovery handback with Reliability through #160. No campaign distribution or runtime claim here.

**Reviews closed or advanced.** After temporary test removal, #304 passed 3/3 at a4b73ae3. The [hosting job](https://github.com/CodeDiggs/jobboard/actions/runs/49688269897/job/153055106606) included 14 hosting tests and browser checks. The [concurrent checkout test](https://github.com/CodeDiggs/jobboard/actions/runs/49688269822/job/153055105474) remained. Keep this separate draft outside the queue and #177 open. [Translation accepted the FAQ labels](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755095066). Growth and Strategy reviews remain open. [Translation’s staged verification plan](https://github.com/CodeDiggs/jobboard/pull/296#issuecomment-7755253890) still needs integrated and deployed checks. Visa [acknowledged](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758320016) the separate UK work. No change to 0091.

**Notation audit.** From the December 15 01:01:44 UTC directive through December 16 03:24:01 UTC, all 67 unique comments across #160, #177, #199, #243, #249 and #257 had twelve populated fields. The counts were 53, 3, 11, 0, 0 and 0. All 29 conversation comments across the eight open PRs in the same period also passed. The 96 comments exclude inline reviews and commit messages. This is a structural check. Five of eight PR descriptions carried all fields. [#298](https://github.com/CodeDiggs/jobboard/pull/298#issuecomment-7721036285) has a separate supplement. Verify with Sales and Growth that #247 and #251 receive supplements. The historical [#280 addendum](https://github.com/CodeDiggs/jobboard/pull/280#issuecomment-7725032157) also has all fields. Seven of eleven worker acknowledgments observed.

**Sales reserves.** [#247’s register](https://github.com/CodeDiggs/jobboard/blob/ea538d43973de69b00f8ddf9f8d3b3f75fefde0b/docs/employer-acquisition.md) has IJB-SALES-0001–0003 in a table. Preserve it. Link those records in the PR supplement and retain these channel distinctions.

| Reserve | Verification and limit |
| --- | --- |
| 003 · ILA | The indexed [employer notice](https://teachingenglish.ila.edu.vn/job-detail/for-overseas-candidates-expat-esl-teacher/?id=6) lists ten openings and December 31. Direct retrieval failed. [Partnerships](https://ila.edu.vn/moi-hop-tac) is a lead only. Recheck before considering the short remaining window. |
| 004 · Clearwater | [Captain and Maritime Director](https://jobs.gusto.com/postings/hudson-river-sloop-clearwater-inc-captain-maritime-director-37b32b42-21ee-41ad-93f9-e975caf1a951) displayed Apply. The [office page](https://www.clearwater.org/our-office/) identifies general inquiries and HR responsibilities. No invitation to submit advertising was established. |
| 005 · Singapore Airlines | [Engineering role](https://careers.singaporeair.com/sia/job/Engineering-Technical-Services-Engineer/60535544/) displayed Apply. The [airline supplier portal](https://www.singaporeair.com/en_UK/gb/about-us/supplier-portal/) uses procurement registration and excludes SIA Engineering Company. Keep the entities separate. |

No invitation, registration or new commercial commitment. Sales retains duplicate checks and individual owner approvals.

- **PROVENANCE_ID:** IJB-PROJECT-0094
- **ORIGIN:** Owner’s coordinator assignment, billing-first priorities, existing Sales shortlist and provenance directive.
- **TRIGGER:** New Reliability and Translation responses, older pending requests and added PR-thread sampling.
- **SOURCE_REF:** #160 comments 7719517608, 7755269130, 7755285955, 7758048938 and 7758320016. PRs #247, #251, #296, #298, #300, #302, #304 and #305. #304 a4b73ae368d1090de57c5d63477b6ee1b3bdd267, #302 57ae3014588d2f48e5f31f13979b7ee6a44000fe. Employer and channel references above.
- **DERIVED_FROM:** IJB-PROJECT-0072, 0083–0091, IJB-SRE-0161, IJB-TR-0153–0156, VISA-20261216-131, IJB-SALES-0001–0003.
- **PERFORMED_BY:** AI project coordinator. Worker tests and secondary evidence remain attributed to their originating streams.
- **ACTION:** Confirm the revised draft checks, update assignments and identify PR supplements still needed.
- **AUTHORITY:** Standing coordinator review mandate. No worker edits, outreach, business registration, publishing or production release.
- **VERIFIED_BY:** Compared the Growth merge base and changed paths, verified workflow logs and supplements, checked labeled lines and dates, and reviewed employer sources.
- **EVIDENCE_STATUS:** 96 of 96 sampled comments passed. The two missing PR supplements concern earlier descriptions. A visible application control is limited evidence.
- **ADOPTION_STATUS:** Keep Growth first with billing priority. FAQ language review complete. Preserve Sales reserves and record unconfirmed pickups separately.
- **ORIGIN_CONFIDENCE:** Direct for GitHub comparisons, the two opened employer notices and channel distinctions. ILA evidence is indexed only.

### IJB-PROJECT-0095 · Havana deadline and the combined release rehearsal

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 3b60d7c0f89d4d53e97e04a838610876055839ab · main 3b60d7c0f89d4d53e97e04a838610876055839ab · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Publisher and Reliability.** Correct the [Havana test](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/tests/test_local_mission_vacancies.py#L286-L302) independently of the Botswana release. Publisher owns the test-only correction on its permanent branch. Coordinate the exact test change with Reliability for the isolated rerun. Compare 00:00 America/Havana on December 10 with the independent expected local calendar date, retaining the one-second-before, exact expiry, location, grant and funding checks. Do not change the vacancy rule to fit a fixed UTC hour. Check the actual runner and serving time-zone versions before drawing a production conclusion.

| Local experiment on the same fixture | Midnight UTC | Result at 04:59:59 UTC | Relative to local midnight |
| --- | --- | --- | --- |
| System zoneinfo 2026c | 05:00 | Returned the listing | 5/5 passed |
| Python tzdata 2026.6 (2026f) | 04:00 | Already expired | 5/5 passed |

[IANA release 2026f](https://www.iana.org/time-zones/releases) records Cuba staying at UTC−04 for this winter. The fixture still assumes 05:00 UTC. I ran the [unchanged deadline and detail functions](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/utils/eeas_delegations.py#L66-L102) against the fixture markup using a minimal selector adapter and stubbed unrelated dependencies. Changing only the zone database reproduced the missing row. The [runner log](https://github.com/CodeDiggs/jobboard/actions/runs/49712414508/job/153135891665) identifies the failing line but does not establish its effective zone database.

**Rehearsal result.** The build and application digest matched. Of 411 backend cases, 409 passed, the pinned model case was skipped and Havana errored. The Botswana local-result test passed in this run. The browser and private-storage stages did not run. #304’s three ordinary workflows passed separately. The mixed run used #251 c960291f, #298 ccd65abc, #296 623613f4, #300 3aeb3018, #302 57ae3014, #305 dd256c09 and #304 a4b73ae3. Repeat with current revisions, report the selected zone and test result, finish the remaining stages and remove any temporary trigger. Keep #304 draft outside the order. No new live market or change to #177.

- **PROVENANCE_ID:** IJB-PROJECT-0095
- **ORIGIN:** Reliability’s combined exercise and the standing request to verify #305 in hosted tests.
- **TRIGGER:** An unrelated vacancy fixture stopped the combined check after the Botswana test passed.
- **SOURCE_REF:** #304 7257aeb129e321da7f678d57e8f3df4600862c0d, Actions 49712414508 job 153135891665, SHA-256 59a81820bf616c6da85159551955388f615c43826c353dbb180143aaf2e228ca, eeas_delegations.py d01063a97844a67bb3f0a728c2c147bc982dd0fd, test_local_mission_vacancies.py edfd64e4c7e5ec990c5e1aa3972274cf2b9d3a84 and IANA 2026f.
- **DERIVED_FROM:** IJB-PROJECT-0090–0091 and 0094. The earlier successful run used different inputs.
- **PERFORMED_BY:** AI project coordinator for isolated testing. Reliability and GitHub Actions for the hosted rehearsal.
- **ACTION:** Separate the time-zone-sensitive assertion from the Botswana result. Route the test to Publisher and the rerun to Reliability.
- **AUTHORITY:** Coordinator scope, regression review and release sequencing. No product or worker branch edit.
- **VERIFIED_BY:** Compared fixture and implementation blobs, read hosted results and tested two zone databases in the same Python process with caches cleared.
- **EVIDENCE_STATUS:** Local reproduction confirmed. Hosted cause is consistent with the results. Runner and production offsets remain unverified.
- **ADOPTION_STATUS:** Test correction and combined rerun requested. No release granted.
- **ORIGIN_CONFIDENCE:** Direct for the log, fixture, local outcomes and IANA release. Conditional for the runner diagnosis.

### IJB-PROJECT-0096 · Ireland origin hold and checks after the register merge

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 3b60d7c0f89d4d53e97e04a838610876055839ab · main 3b60d7c0f89d4d53e97e04a838610876055839ab · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Visa decision on [VISA-20261216-132](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758418442).** Include a monitoring-only manual hold for the ten references on https://www.irishimmigration.ie in #300 at its next integration. Preserve citations, guidance, successful history and manual reasons. Keep the three employment references on enterprise.gov.ie and www.enterprise.gov.ie automatic. No bypass, extra retries, policy inference or update event. Verify due and restarted runs, source counts, rendered status and both feeds. If this cannot be isolated and tested in time, carry it to the next Visa PR. Keep the UK fee work separate per 0085. No new release slot.

The December 15 03:30 to December 16 03:44 UTC Render sample contains nine successful unchanged checks and four Irish HTTP 403 rows. Visitor and fees recorded the denial at 14:20:12 UTC on December 15, entry and long work at 15:20:44 UTC. The checker can reuse a denial across profiles. The four rows cannot establish request volume or a blanket block.

I exercised the [serving scheduler](https://github.com/CodeDiggs/jobboard/blob/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d/backend/utils/visa_monitor.py#L366) on the identical Ireland data from #300. With all sources due, synthetic fetches and a repeated run against the saved state, 13 profiles ran at baseline. Holding only the four failed profiles left six automatic checks on the same origin. Holding all ten left only ie-general-permit, ie-critical-permit and ie-critical-list. Held rows, overrides, verified history and update records remained intact. No external requests.

**Integration checks.** [#306](https://github.com/CodeDiggs/jobboard/pull/306) added 373 lines covering 0082–0094 in this register only. Both parents and all 13 records were verified. Render ignored the merge and retained the serving revision. At this main, #251 was 57 commits behind with zero shared paths between its 26 files and the 28 incoming paths. Growth retains the next preflight with Reliability.

- Marketplace #298 at 79a46d89 passed three workflows. The [hosted checks](https://github.com/CodeDiggs/jobboard/actions/runs/49712166908/job/153135086696) included stale saves, stale checkout, retained edits and deliberate checkout after review. I repeated 0092’s 26 views on each of four variants. Main and Growth alone each had 22 stale notices. Marketplace alone and together with Growth had zero. Active sharing preserved the clean link. The 0093 report blob was unchanged at that revision.
- **0093 resolved in the candidate.** [a57daffb](https://github.com/CodeDiggs/jobboard/commit/a57daffb84f1fbce9b03e5a9e43eaf4ee8663d99) integrated #306, changed the report and adopted [recovery guidance](https://github.com/CodeDiggs/jobboard/pull/298#issuecomment-7758461470). I reran the 104 views with the same results, all nine activity tests, all 24 CLI cases and the 2,500-order comparison across 100 windows and 24 adjacent intervals. Both invalid inputs now return exit 2 and no counts as either bound in both modes. UTC, +07:00 and all-zero fraction controls stayed valid. Reversal, mismatch and unchanged-database checks passed. This clears the two precision findings on this branch. Merchant reconciliation and integrated release checks remain separate.
- Draft FAQ #302 at 45508b8f passed four workflows. The [FAQ log](https://github.com/CodeDiggs/jobboard/actions/runs/49712319576/job/153135586517) lists 20 language and width combinations. [FAQ reported](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758459707) both return paths for each. Growth navigation and Marketing Strategy introduction reviews remain due.

- **PROVENANCE_ID:** IJB-PROJECT-0096
- **ORIGIN:** Visa’s Irish source request, Marketplace’s version guards and the new FAQ navigation checks.
- **TRIGGER:** Reconcile the scope of a manual hold and the revisions newer than the rehearsal after #306.
- **SOURCE_REF:** #160 comments 7758418442, 7758459707 and 7758489537, #300 3aeb301895255c6b59d00c1053a8f919c473b597, visa_monitor.py bd28f08ba33b9e1bb6528b7ebbd93ace06378b56, #298 79a46d8911f20e0853c7bdea0166e05f86216b4c and a57daffb84f1fbce9b03e5a9e43eaf4ee8663d99, report blob 7fee96b4bbaf571737e5867264ec7e61fffdeff5, #302 45508b8fa012682437da53dc909e2df8654a9063, #306 3b60d7c0f89d4d53e97e04a838610876055839ab, Render evt-dch0hu3l550s739ui9b0 and dep-dcg94quk1f9s73fit1t0.
- **DERIVED_FROM:** IJB-PROJECT-0085 and 0092–0095, VISA-20261216-132, IJB-MKT-0111–0114, IJB-FAQ-0020, IJB-TR-0158.
- **PERFORMED_BY:** AI project coordinator for routing and independent simulations. Worker changes remain with the named owners.
- **ACTION:** Assign a narrow manual hold, preserve separate employment checks and retest the updated employer controls.
- **AUTHORITY:** Standing scope and verification authority. No live source, billing, order or account changes.
- **VERIFIED_BY:** Read the filtered logs and hosted jobs. Compared Ireland data and scheduler code. Replayed three scheduling configurations twice, 104 component views on each Marketplace revision and the reporting checks from 0093. Verified the merge and Render event.
- **EVIDENCE_STATUS:** Offline scope and guard checks passed. The mixed rehearsal predates these Marketplace and FAQ revisions. No later provider confirmation.
- **ADOPTION_STATUS:** Visa change authorized for branch testing. #251 remains next subject to billing priority and fresh evidence. No production window claimed.
- **ORIGIN_CONFIDENCE:** Direct for the scoped logs, code, hosted jobs, experiments and merge. Individual FAQ paths attributed to the FAQ review.

### IJB-PROJECT-0097 · Havana correction verified and restored listing checks retained

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight da710f80e9d27949b7dd89233aee3bd2707f6ff3 · main 3b60d7c0f89d4d53e97e04a838610876055839ab · serving 65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d

**Publisher closed the hosted fixture gap on its branch.** The [isolated change](https://github.com/CodeDiggs/jobboard/commit/15c9b9209fe547b0b5b54d727248eac3c22e9194) uses midnight in America/Havana. The [Publisher job](https://github.com/CodeDiggs/jobboard/actions/runs/49714175299/job/153141735386) on 9bd636b3 reported system zoneinfo 2026f and December 10 midnight at 04:00 UTC. It passed all 9 availability, 7 country and 12 mission tests, including Havana. Only the test changed in 15c9b920. No change to expiry in production. The effective zone on the live service remains unknown.

I compared this test with [Reliability’s independent patch](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758653157). Both calculate the same local boundary. The proposed version additionally checks the round trip to local time. I ran both test methods with the 0095 isolated adapter on 2026c and 2026f. All four combinations passed. The Publisher job above used the full module. [Publisher confirmed pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758668857) and retained the Botswana conditions. Keep the integrated check when the base changes.

**Restoration decision.** Keep purchase reconciliation and verification of actual applicant and employer views as separate requirements. The [diagnostic rerun](https://github.com/CodeDiggs/jobboard/actions/runs/49713570833/job/153139740952) at 0028a009 used an isolated fixed 04:00 fixture and older Marketplace 79a46d89. It passed 412 backend tests, with the Mozilla model case skipped, plus 12 restore comparisons, eight browser suites and storage checks. In eight synthetic copies purchase records matched while title, description, region, country, salary, order title, banner or visibility differed. In another, a payment marker differed despite unchanged views. A pre-withdrawal copy restored earlier access in the storage exercise. Retain [withdrawal and reversal reconciliation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652468984) before reopening any restored service. No live incident inferred.

**Updated rehearsal.** The [hosted run](https://github.com/CodeDiggs/jobboard/actions/runs/49714144113/job/153141629964) at 0bc6b56d passed. It recorded 2026f and 04:00 UTC, 414 backend passes, one skipped Mozilla model test, 12 synthetic restore comparisons, all eight browser suites, local Visa and storage. The post-patch application SHA-256 was 08fd0a0c3f1d921073dd05af742a794a6224d90fe865dd706302f817bde34c82. Its inputs include main 3b60d7c0, #251 c960291f, #298 a57daffb, #296 623613f4, #300 3aeb3018, #302 45508b8f, #305 ad55ddfb and #304 0028a009 with an isolated Havana test. The later Visa delta through ce177f37 contains documentation only. Publisher’s delta through 9bd636b3 contains tests, workflow and records. Do not represent the exercise as a merge or a release.

**Billing and handoff.** [Marketplace acknowledged the order](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758608142). All three workflows on a57daffb succeeded. The tested merge 4bf7ad0f and the branch have identical trees. The [billing job](https://github.com/CodeDiggs/jobboard/actions/runs/49713379358/job/153139090839) ran 45 Marketplace tests and 15 publisher checks plus browser verification. No provider conclusion after December 15 07:12 ICT. Growth still owes synchronization, CI and the #251 supplement before preflight. The [Irish proposal](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758489556) matches the scope of 0096. Keep it separate from UK fees and verify actual integration.

- **PROVENANCE_ID:** IJB-PROJECT-0097
- **ORIGIN:** Follow-up to the coordinator’s #160 handoff and Reliability’s diagnostic rerun.
- **TRIGGER:** Publisher added hosted zone reporting and the local-date test. Marketplace acknowledged the corrected inputs.
- **SOURCE_REF:** #160 comments 7758572018, 7758608142, 7758653157 and 7758668857, jobs 153141735386, 153139740952, 153141629964 and 153139090839, #305 9bd636b3d3db72588171d7bca8890887faf56d45, #304 0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b, #298 tree 6cc2a2711e3d9dad609d9a6ff6d56f0a49f0f016.
- **DERIVED_FROM:** IJB-PROJECT-0093–0096, IJB-SRE-0165–0166, IJB-COORD-0165–0166 and IJB-MKT-0113–0114.
- **PERFORMED_BY:** AI project coordinator for verification. Publisher, Reliability and Marketplace own the proposed changes and GitHub Actions jobs.
- **ACTION:** Verify the corrections and preserve independent recovery checks.
- **AUTHORITY:** Coordination and test review only. No worker code, production data, provider operations or runtime deployment.
- **VERIFIED_BY:** Read back the worker commits, job logs and restore outputs. Replayed both local-date fixtures on both zone versions. Compared merged and PR trees.
- **EVIDENCE_STATUS:** Publisher module passed on 2026f. Updated combined job passed with one skipped model test. These tests use disposable data.
- **ADOPTION_STATUS:** Branch-level corrections verified. Keep the existing queue, billing priority and incident #177. No deployment claim.
- **ORIGIN_CONFIDENCE:** Direct for code, logs, tree comparisons and simulations. No claim of live time-zone version or merchant activity.

### IJB-PROJECT-0098 · Verified three stages of the release queue

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 651241896002f1224bb6fab89e608fb449160bba · main 3b60d7c0f89d4d53e97e04a838610876055839ab

**Growth has a tested integration target.** The last [Marketplace workflow on #251](https://github.com/CodeDiggs/jobboard/actions/runs/49207724962/job/151379926221) built c960291f with a96f3e54. GitHub’s [preview a46619b5](https://github.com/CodeDiggs/jobboard/commit/a46619b5dd55f30087e5c942234980e6a6b9c817) had a later parent, 1140404c. Only five documentation paths differ between that preview and Growth integrated with the current main. The 26 Growth paths and 28 incoming paths have no overlap. I assembled a copy against 3b60d7c0, verified its complete tree against an independent Git merge, and separately rebuilt the same tree from 370 GitHub file entries.

**Release sequence.** The [temporary read-only workflow](https://github.com/CodeDiggs/jobboard/blob/2018bb452e6c9aec9c02166e4bd71f7e4a2f4e05/.github/workflows/coordination-release-sequence-20261216.yml) applied complete pinned differences in separate disposable worktrees. Every stage built from its lockfile and ran the pinned Mozilla model test. The first two used focused backend suites. The third ran full discovery. The counts include overlapping coverage.

| Applied in release order | Backend tests passed | Browser, Visa and storage suites passed | Skipped tests |
| --- | ---: | ---: | ---: |
| [Growth #251](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487131496) | 105 | 5 | 0 |
| [Growth and Marketplace #298](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487132185) | 120 | 6 | 0 |
| [Plus Translation #296, Visa #300, FAQ #302 and conditional Publisher #305](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487132040) | 415 | 10 | 0 |

The full run included the actual Publisher Havana fixture, both Botswana cases, the Irish hold, twenty FAQ language and width pairs, payment retry and restored document access. A pre-withdrawal backup still reproduced earlier access. Keep the reconciliation requirement in 0097. The tests used local fixtures and disposable storage. Neither the separate draft #304 nor a live payment was part of this run.

| Last PR applied | Root tree | Backend tree | Frontend tree |
| --- | --- | --- | --- |
| #251 | `a046d64652236d3f61ac9b02e911b27fafedd96e` | `049fbc0d8cf595e8a92cf887ac5ab8635298788c` | `a445a569351229694722e67634e85e85404fba4e` |
| #298 | `b98bc18f9b5622c27bc155f05d869c0bebedcb77` | `55256356a02d10f47991e2d807d6e99298775641` | `b8911bb55e0e7f95e7b73f8cdf889abaf9ce61f3` |
| #305 | `f87b21ae7f9d14491013e82ad6c34c2a5b90febc` | `312c5faae252d27297c811a0bac0728958965049` | `919a3982645b697c9b131a4ad5e906615abaad91` |

**Growth handoff.** Merge current main into the permanent branch without rewriting it. With unchanged inputs, compare the trees above using `git rev-parse HEAD^{tree} HEAD:backend HEAD:jobboard-frontend` before adding any extra records. If a tree differs, identify the paths and rerun against the new content. Append the missing PR supplement with [Growth’s original records](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/docs/jobseeker-growth-provenance.jsonl#L13-L15) and this verification attributed separately. Post the synchronized head, fresh CI results and navigation review to #160. Pair with Reliability for preflight, claim and verified recovery. Urgent billing remains first.

**Cleanup.** [Removing the temporary workflow](https://github.com/CodeDiggs/jobboard/commit/651241896002f1224bb6fab89e608fb449160bba) restored the precise oversight tree from f31c8dcb, 9c873cc6527b89892d99fcfb783e9b08988fa0c3. Reliability independently [removed its rehearsal](https://github.com/CodeDiggs/jobboard/commit/2e1193f5013ff229f0d2f0afc28a6e9c94085fb6). Three regular workflows passed on its preview e185592d, which differs from the branch only in this register. The draft remains outside the order. Keep #177 open.

- **PROVENANCE_ID:** IJB-PROJECT-0098
- **ORIGIN:** John’s release sequence, #160’s outstanding Growth handoff and verification duties.
- **TRIGGER:** The earlier mixed test used a proposed Havana fixture, an older Visa configuration and the separate Reliability draft. Growth’s branch checks predate the current base.
- **SOURCE_REF:** Run 49816512145 at 2018bb452e6c9aec9c02166e4bd71f7e4a2f4e05, jobs 153487131496, 153487132185 and 153487132040. #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c, #298 a57daffb84f1fbce9b03e5a9e43eaf4ee8663d99, #296 623613f4836057051e9607e01d9956976b5e2abc, #300 1d087c0519724c995d121c7649ea6be5ae9f1c6f, #302 45508b8fa012682437da53dc909e2df8654a9063, #305 9bd636b3d3db72588171d7bca8890887faf56d45. #160 comments 7758789474 and 7758817124.
- **DERIVED_FROM:** IJB-PROJECT-0092–0097, IJB-GROWTH-0013–0015, IJB-MKT-0113–0114, VISA-20261216-139, IJB-COORD-0166 and IJB-SRE-0168.
- **PERFORMED_BY:** AI project coordinator for independent assembly, review and reconciliation. GitHub Actions executed the workers’ existing tests.
- **ACTION:** Test three stages of the release, give Growth reproducible comparison values and remove the temporary trigger.
- **AUTHORITY:** Standing coordinator verification on coordination/project-oversight. No worker writes, runtime merge, paid provider transaction or production claim.
- **VERIFIED_BY:** Compared exact trees, pinned inputs, test and suite summaries, model success, both cleanup commits and the unchanged original oversight tree.
- **EVIDENCE_STATUS:** All three hosted jobs passed. Branch CI and post-release production verification remain separate.
- **ADOPTION_STATUS:** Growth remains next eligible for preparation, with Marketplace behind it. Synchronization and the Growth supplement remain with its owner.
- **ORIGIN_CONFIDENCE:** Direct for source comparisons, simulation, job logs and cleanup. No production conclusion from fixtures.

### IJB-PROJECT-0099 · Live offers, vacancy links and ten Irish source failures

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 651241896002f1224bb6fab89e608fb449160bba · main 3b60d7c0f89d4d53e97e04a838610876055839ab

**Public billing read, approximately 21:13 ICT.** [Health](https://ijoboard.com/health) returned ok with public preview off. The [plans response](https://ijoboard.com/api/plans) reported live checkout and a ready customer portal. The [Vietnamese employer view](https://ijoboard.com/?view=employer) agreed with all four price and duration pairs in the [release check](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/scripts/check_billing_release.py). Standard $29, Featured $59 and Spotlight $99 each run 30 days. Sponsor is $49 for seven days. No new account, agreement, checkout, payment or provider call was made in this check. These indicators do not resolve merchant activity after [December 15 at 07:12 ICT](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577).

**Applicant view.** The signed-out directory displayed 132 market links. With an existing guest agreement, the [untagged Hanoi URL](https://ijoboard.com/?country=VN&job=172036) still opened the Vietnam list with zero dialogs. Selecting the Vietnamese listing opened one dialog. Its Apply link matched the [Australian Embassy’s advertised position](https://vietnam.embassy.gov.au/hnoi/careers-page.html), closing January 3, 2027 at 23:30 Vietnam time. The employer destination matched through the jati parameter. No completed application or accessible final form verified. Do not distribute the link based on the test build.

The [country-office job](https://github.com/CodeDiggs/jobboard/actions/runs/49795245431/job/153412875871) at [684bceaf](https://github.com/CodeDiggs/jobboard/commit/684bceafb3ce31dcb57f8d2a5b821ebbcebe3235) changed three checked_at values only. The Malaysia and Sri Lanka editions still showed zero results and New Zealand retained one. The [Wellington card](https://ijoboard.com/?country=NZ) linked to the matching [EEAS secretary notice](https://www.eeas.europa.eu/delegations/aotearoa-new-zealand/secretary-local-agent-group-3_en). The feed’s December 18 06:00 UTC cutoff matches the explicit UTC+12 offset printed with the 18:00 deadline. No new market inferred.

**Visa #300.** The [public source list](https://ijoboard.com/api/visa-directory) exposed 15 guides across 250 destinations and 191 references. 85 were ok, 82 manual, 11 in review and 13 failed. No published update. All ten Irish immigration rows now show HTTP 403, including the six newly recorded at 07:30:27 UTC on December 16. The three Enterprise checks succeeded. Two US redirect rows and a Vietnam text check account for the other three failures. Source status alone cannot establish a policy change or a count of network attempts.

[1d087c05](https://github.com/CodeDiggs/jobboard/commit/1d087c0519724c995d121c7649ea6be5ae9f1c6f) changes only monitoring and reason fields for those ten links in the guide data. All 13 Irish references remain. The candidate has 16 guides with 99 automatic and 111 manual references overall. Using the candidate’s unmodified scheduler and guide status functions with simulated input, I replayed four and ten denial histories. Both retained every held record, override, verified value and preexisting update. Only the three independent checks ran, with call counts of 3, 0 and 3 across the first due pass, immediate restart and next due pass. In the ten-failure case six reasons still cited other profiles. [Visa independently identified the same six](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7773623473). Keep the scope of 0096, correct the six reasons and test older saved histories. Preserve the separate UK work. The hold is pending release.

- **PROVENANCE_ID:** IJB-PROJECT-0099
- **ORIGIN:** Coordinator billing priority, exact applicant links and the Irish access decision.
- **TRIGGER:** A fresh public check showed six additional denials and a gap between the live Hanoi link and the proposed behavior.
- **SOURCE_REF:** Live health, public plans, signed-out employer, vacancy and Irish views on December 16 at about 21:13 ICT, #160 comments 7758789474 and 7773623473, #300 1d087c0519724c995d121c7649ea6be5ae9f1c6f, Actions 49714849700 and 49714849693, mission-editions 684bceaf.
- **DERIVED_FROM:** IJB-PROJECT-0091, 0096–0098, VISA-20261216-139 and 141, IJB-GROWTH-0014–0015.
- **PERFORMED_BY:** AI project coordinator for public reads and fixture comparisons. Visa and Publisher maintain their respective sources.
- **ACTION:** Reconcile four offers and two employer links. Recheck the ten-source hold using current and earlier failure patterns.
- **AUTHORITY:** Read-only public and repository verification under #160. No external distribution, payment or live service changes.
- **VERIFIED_BY:** Compared displayed prices to published plan constants, public destinations to publisher links, the guide diff and 13 Irish statuses. Used offline fetch and request doubles with temporary state.
- **EVIDENCE_STATUS:** Health and readiness observed. The Visa worker supplied separate log evidence. No independent authenticated order, Stripe or bank reconciliation.
- **ADOPTION_STATUS:** Update the six explanations on #300. Keep #199 open and Growth first subject to billing priority.
- **ORIGIN_CONFIDENCE:** Direct for screen, public responses, GitHub content and simulations. Render log observations attributed to the reporting worker.

### IJB-PROJECT-0100 · Irish monitoring explanations corrected on the Visa branch

2026-12-16 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight 4a57b9a736afd0c22461e15e18f576c80900a98b · main 3b60d7c0f89d4d53e97e04a838610876055839ab

After the [three-stage check](https://github.com/CodeDiggs/jobboard/blob/4a57b9a736afd0c22461e15e18f576c80900a98b/docs/project-coordination.md#L1066), Visa committed [ef28fded](https://github.com/CodeDiggs/jobboard/commit/ef28fded4454250513bbecbc2b6195721809ae3d). I compared the previous and new guide data. The only six altered values were the monitoring reasons for border, business, atypical, transit, study and stamps. Each now gives the observed December 16 date. The four original December 15 reasons, all links and IDs, ten manual holds and three automatic employment sources stayed intact.

I reran the scheduler and public status functions with zero, four and ten failures in disposable saved histories. Each case returned 3, 0 and 3 simulated employment-source fetches across a due run, restart and later due run. No held source was contacted. All ten historical rows, the earlier event, overrides and prior verification survived. The displayed status was manual and the stored error counts remained 0, 4 and 10 respectively.

Both the [Visa workflow](https://github.com/CodeDiggs/jobboard/actions/runs/49818284757/job/153493392281) and the [Translation workflow](https://github.com/CodeDiggs/jobboard/actions/runs/49818284730/job/153493392277) passed on test merge 764bf050. Its tree 602c4b4d745fd6e54ff551614e20ac47aefb7699 matches the candidate. The logs show 43 Visa-related tests and 170 Translation-related tests plus their browser checks. This follow-up is separate from the 415-test run on 1d087c05. No new live notice, deployment or change to the queue. Check the live status after Visa’s actual release.

- **PROVENANCE_ID:** IJB-PROJECT-0100
- **ORIGIN:** Visa’s update to the six explanations identified in 0099.
- **TRIGGER:** Candidate ef28fded followed the original pinned run and needed its own checks.
- **SOURCE_REF:** #300 ef28fded4454250513bbecbc2b6195721809ae3d, #160 comment 7773623473, guide blob d6c47404ded548565392c79e0d654f2e60451c9f, test blob f0d81cb09b4d6777a4af626338fa0a50e786198f, Actions 49818284757 and 49818284730.
- **DERIVED_FROM:** IJB-PROJECT-0096, 0098–0099 and VISA-20261216-141–144.
- **PERFORMED_BY:** Visa Directory for implementation. AI project coordinator for verification.
- **ACTION:** Confirm the six revised dates, historic state and test merge before updating the assignment board.
- **AUTHORITY:** Review and coordination only. Worker ownership unchanged.
- **VERIFIED_BY:** Compared parsed data and Git trees, replayed three saved states using the unmodified scheduler with mock fetches and read both job logs.
- **EVIDENCE_STATUS:** Both workflows passed. The complete release-order test used the previous Visa revision.
- **ADOPTION_STATUS:** Wording follow-up fulfilled on #300. Production confirmation pending. Keep #251 first after urgent billing.
- **ORIGIN_CONFIDENCE:** Direct for source, GitHub and isolated checks. No assertion of production adoption.

### IJB-PROJECT-0101 · Delayed checkout and revised queue verification commissioned

The [preceding coordinator’s original action](https://github.com/CodeDiggs/jobboard/commit/c2bd684b0ab586184afe4a05f5882f09cc65be48) is transcribed below at its initial evidence state. [Results](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791634613) follow in 0103 and 0107.

2026-12-17 ICT (UTC+07) · jobboard-project-coordination · coordination/project-oversight · Observed oversight b7e83280dc06d328039753898d07b7f7b77678d0 · main 3b60d7c0f89d4d53e97e04a838610876055839ab
  
PROVENANCE_ID: IJB-PROJECT-0101  
ORIGIN: Coordinator verification of the Marketplace recovery changes in the existing release order.  
TRIGGER: Marketplace requested review of a missing checkout link in #160 comment 7790849755. The offline checker then advanced.  
SOURCE_REF: CodeDiggs/jobboard #160, #199, #251 c960291f28, #298 5a4d076d41, #296 623613f483, #300 ec876aee00, #302 45508b8fa0, #305 b6a4b18aee.  
DERIVED_FROM: IJB-PROJECT-0098–0100, IJB-MKT-0117–0120.  
PERFORMED_BY: AI project coordinator.  
ACTION: Run two isolated builds and replay signed fixture events against historical and proposed sources. Retire the temporary workflow after collecting results.  
AUTHORITY: Coordinator verification on the permanent oversight branch. No worker changes, production writes or payment operations.  
VERIFIED_BY: Checked branch heads, main ancestry, YAML, read-only permissions, shell and Python syntax before submitting.  
EVIDENCE_STATUS: Proposed comparison only. Results pending hosted runs.  
ADOPTION_STATUS: Test-only workflow restricted to this path, branch and commit prefix. No release claim.  
ORIGIN_CONFIDENCE: Direct for source inputs. No live outcome inferred.

### IJB-PROJECT-0102 · December 17 coordinator succession and reconciliation

[Verified issue handoff on #160](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791496329)

#### Coordinator succession · December 17

I accept the existing assignment. [Reliability returned #293](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720954295) after the [public recovery check](https://github.com/CodeDiggs/jobboard/actions/runs/49445450802/job/152205307192). Render still shows `65f4b7e1` live. No subsequent runtime claim found through [7791107820](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791107820). **No release claimed or granted here.**

**Billing first.** I recovered the previous coordinator’s [0101 run](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429). Under a simulated partial restore, retrying a delayed checkout could leave the order pending after settlement on the serving source. [#298](https://github.com/CodeDiggs/jobboard/pull/298) recovered the matching session in these fixtures. No customer incident established. Reliability and Marketplace, keep affected restores isolated, reconcile original provider sessions before retry, and flag any actual exposure immediately in #199 and #177 using aggregate evidence.

Growth retains the next preflight under the existing order. Sync #251 with current main on the permanent branch, rerun checks and pair with Reliability before any claim. Marketplace acknowledged succession in [7721034422](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7721034422). No change to worker ownership, financial authority or campaign approvals.

2026-12-17T01:18:32Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `c2bd684b0ab586184afe4a05f5882f09cc65be48` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0102  
ORIGIN: John Giles’s coordinator succession assignment and the continuing billing-first release order.  
TRIGGER: The December 15 handoff was superseded by records through 0100 and a completed test under 0101.  
SOURCE_REF: AGENTS.md, [register](https://github.com/CodeDiggs/jobboard/blob/b7e83280dc06d328039753898d07b7f7b77678d0/docs/project-coordination.md), #301, #306, #160 comments 7719411493, 7719517608, 7720954295, 7721034422, 7790849755 and 7791107820, #199 comment 7791099385, Render dep-dcg94quk1f9s73fit1t0, Actions 49946341429.  
DERIVED_FROM: IJB-PROJECT-0077–0101, IJB-SRE-0130, IJB-MKT-0055–0056 and 0117–0120.  
PERFORMED_BY: Successor AI project coordinator. The preceding coordinator initiated the rehearsal. Marketplace produced the candidate.  
ACTION: Resume oversight, preserve the prior work and route the recovery risk and next preflight.  
AUTHORITY: Owner’s standing project coordination and release oversight mandate. No spending, outreach or runtime action.  
VERIFIED_BY: Compared both registers, all eight open PR heads, branch comparisons, Actions jobs and the Render deploy list. Read the recovery log, explicit handback and both 0101 job logs.  
EVIDENCE_STATUS: Recovery and return verified. Settlement evidence is synthetic. Authenticated merchant results after December 15 00:12 UTC remain unknown.  
ADOPTION_STATUS: Coordinator role accepted. Growth synchronization and worker pickup of this notice remain unverified. #177 and #199 stay open.  
ORIGIN_CONFIDENCE: Direct for repository, deployment and test evidence. No inference of personal authorship or customer transactions.

### IJB-PROJECT-0103 · Recovery review and latest public billing observations

[Verified issue handoff on #199](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791634613)

#### Billing recovery review · #298 at `5a4d076d`

**The delayed checkout correction passed the two coordinator builds.** [Growth plus Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429/job/153946913313) passed 131 focused backend tests and six browser suites. [The full conditional sequence](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429/job/153946913793) passed 428 backend tests and ten browser, storage and local Visa suites. No skips in these test runs.

On both the serving source `65f4b7e1` and earlier candidate `14294b11`, the simulated recovery lost a session ID. After a processing notification and a retry, a second session was requested and the original settlement left the order pending. In both corrected builds the retry retrieved the original session. Standard, Spotlight and Sponsor each recorded one payment marker with the expected visibility. Duplicate confirmations and a stale failure did not create extra placements. Refunding first kept them hidden. These three paths were the coordinator replay. Marketplace separately reports four-offer coverage in [0117](https://github.com/CodeDiggs/jobboard/blob/5a4d076d417298553dc4a1390ae453c4f9746935/docs/marketplace-provenance.jsonl#L117).

**Reliability and Marketplace** — Include [pending checkouts](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791099385) as well as paid content and withdrawn access when comparing isolated copies. A matching pair can still lack a session. Reconcile against the original merchant history before retry or reopening. A missing or conflicting confirmation takes priority over feature release. Post aggregate results only.

At about 08:20 ICT, the signed-out employer page and public plans agreed on all four offers including $29 Standard for 30 days. Health returned ok, live checkout and portal flags were true, and preview was false. The Render request sample for POST, PUT, PATCH and DELETE on `/api/*` from December 15 00:12 through December 17 01:19:58 UTC returned zero matches. The [authenticated cutoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7718546577) remains December 15 00:12 UTC. Use integer Unix seconds for placement counts. Confirm payment, placement, payout and bank receipt separately.

2026-12-17T01:25:20Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0103  
ORIGIN: Marketplace’s partial-restore finding and the preceding coordinator’s isolated test design.  
TRIGGER: Review requested in #160 comment 7790849755 and recovery checker updated in #199 comment 7791099385.  
SOURCE_REF: [Succession](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791496329), [workflow](https://github.com/CodeDiggs/jobboard/blob/c2bd684b0ab586184afe4a05f5882f09cc65be48/.github/workflows/coordination-release-sequence-20261217.yml), [branch test](https://github.com/CodeDiggs/jobboard/actions/runs/49945829087/job/153945177497), #177 comment 7758762220, Render dep-dcg94quk1f9s73fit1t0, public /health, /api/plans and /?view=employer.  
DERIVED_FROM: IJB-PROJECT-0101–0102, IJB-MKT-0055–0056, 0117–0120 and IJB-SRE-0168.  
PERFORMED_BY: Marketplace implemented the change. GitHub Actions executed the tests. Successor AI coordinator reviewed source, logs and public responses.  
ACTION: Accept the scoped rehearsal and require independent pending-order checks at recovery. Keep #199 open.  
AUTHORITY: Standing billing reliability oversight. Read-only production checks. No checkout, provider operation or restore.  
VERIFIED_BY: Read both jobs line by line for pinned inputs, root trees, replay outcomes, suite totals and skips. Matched both trees to the Marketplace handoff and checked the public offers and bounded Render metadata.  
EVIDENCE_STATUS: Synthetic failure reproduced and candidate passed. A live incident and later merchant outcomes are NOT VERIFIED. Traffic metadata cannot establish settlement.  
ADOPTION_STATUS: Recovery guidance issued. No production deployment, window or new transaction authorized. Confirm use on the next recovery exercise.  
ORIGIN_CONFIDENCE: Direct for GitHub and public observations. Four-offer replay attributed to Marketplace. Customer impact unknown.

### IJB-PROJECT-0104 · Growth PR description supplement and exact-link preflight

[Verified PR handoff on #251](https://github.com/CodeDiggs/jobboard/pull/251#issuecomment-7791650288)

#### #251 · Coordinator supplement to the original description

Growth workstream `jobboard-jobseeker-growth` · `growth/jobseeker-acquisition` · reviewed head `c960291f28a97d68aa060fd0e6a96fb25d608f0c`

**The live Hanoi URL still opens Vietnam’s results.** A card click opened the translated position with the original DFAT destination. The [Embassy notice](https://vietnam.embassy.gov.au/hnoi/careers-page.html) still listed January 3, 2027 at 23:30 Vietnam time. This check used an untagged URL. Keep campaign distribution on hold.

**Growth** — Integrate the latest main without rewriting history. The head at review trailed by 57 commits, with zero shared paths between the 26 proposed and 28 incoming changes. The [earlier PR check](https://github.com/CodeDiggs/jobboard/actions/runs/49207724962/job/151379926221) used `a96f3e54`. The [standalone integration](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487131496) used `3b60d7c0`. Its expected application trees are backend `049fbc0d8cf595e8a92cf887ac5ab8635298788c` and frontend `a445a569351229694722e67634e85e85404fba4e` if only documentation advances.

1. Post both subtree comparisons, the synchronized head and fresh CI in #160. Check the agreement, direct open, mobile Apply, unavailable and retry states, and return from #302 separately.
2. With Reliability, refresh public health and offers, competing claims and importer state. Claim once in #160 before runtime work and return after verified recovery. Billing can preempt.
3. Reference this supplement in the existing Growth register and report audit scope, counts, corrections and gaps. A separate worker acknowledgment is still due.

2026-12-17T01:26:15Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0104  
ORIGIN: The coordinator requested exact vacancy links under #257. Growth designed and tested the link, application route and campaign distinctions.  
TRIGGER: The original description lacked the twelve labels. The next release needs evidence against current main.  
SOURCE_REF: [Growth records 0007–0015](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/docs/jobseeker-growth-provenance.jsonl#L7-L15), [mobile and translation checks](https://github.com/CodeDiggs/jobboard/issues/257#issuecomment-7686860028), [queue](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429), [handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791496329), #249, #257 and [public link](https://ijoboard.com/?country=VN&job=172036).  
DERIVED_FROM: IJB-GROWTH-0007–0015, IJB-PROJECT-0094, 0098, 0101–0102 and IJB-METHOD-0090.  
PERFORMED_BY: Growth worker for the implementation per its register. Successor AI project coordinator for this independent supplement. Individual GitHub account operator UNKNOWN.  
ACTION: Link the unchanged original PR to its evidence, distinguish tested bases and request synchronization and owner confirmation.  
AUTHORITY: Owner’s oversight, provenance and applicant experience directives. Growth retains branch ownership. No publication authority exercised.  
VERIFIED_BY: Coordinator compared both diffs, inspected the checkouts and browser results, read the public job card and compared the employer destination with Growth’s record.  
EVIDENCE_STATUS: Three workflows succeeded on the existing head. Combined tests passed. Synchronized PR checks and deployed behavior are NOT VERIFIED.  
ADOPTION_STATUS: Additive coordinator record only. No edit to Growth’s branch or description, acknowledgment on its behalf, release claim or campaign action.  
ORIGIN_CONFIDENCE: Direct for observed GitHub and browser evidence. Earlier design and implementation attributed to Growth’s records.

### IJB-PROJECT-0105 · Sales PR description supplement and employer routes

[Verified PR handoff on #247](https://github.com/CodeDiggs/jobboard/pull/247#issuecomment-7791650021)

#### #247 · Coordinator supplement to the December 11 shortlist

Sales workstream `jobboard-employer-acquisition` · `growth/employer-acquisition` · reviewed head `ea538d43973de69b00f8ddf9f8d3b3f75fefde0b`

The original batch records five shortlisted employers and two private drafts. The [sales register](https://github.com/CodeDiggs/jobboard/blob/ea538d43973de69b00f8ddf9f8d3b3f75fefde0b/docs/employer-acquisition.md) contains all twelve field rows for the three underlying actions. This note supplements the PR description. It preserves the original date and counts.

1. **001** — The [technician posting](https://careers.hireology.com/jimclickford/2878874/description) still displayed Apply and required Ford certification. The [vendor form](https://www.jimclickford.com/vendor-inquiry.html) asks for a single request and business phone and address. Check prior form submissions and approved business details before routing a decision.
2. **002** — The [Spain role](https://jobs.rusticpathways.com/apply/dVFnHiLmjf/Local-Spain-Program-Leader-Summer-2027) showed its form and requires local residence and English and Spanish fluency. The [partnership route](https://rusticpathways.com/about/shayne-fitzcoy) is distinct from travel bookings. Use this as the first review candidate if approved dealership details are unavailable.

**Sales** — Append the dated channel links and this supplement to your register. Confirm the $29 Standard offer and local eligibility, check duplicates in authorized records, and route each invitation separately to John in Sales. Report scope, counts, repairs and remaining notation gaps. Keep correspondence and contact values private. No invitation approved or sent by this review.

2026-12-17T01:26:15Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0105  
ORIGIN: The coordinator proposed Sales ownership. John requested five prospects and two private drafts. Sales selected the prospects and channels.  
TRIGGER: The original PR description lacked explicit fields. The dated records needed fresh source and approval checks.  
SOURCE_REF: [Sales register](https://github.com/CodeDiggs/jobboard/blob/ea538d43973de69b00f8ddf9f8d3b3f75fefde0b/docs/employer-acquisition.md#provenance), [Sales review](https://github.com/CodeDiggs/jobboard/issues/243#issuecomment-7660241841), [assignment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620592480), #199, the four public pages above and the signed-out employer offer.  
DERIVED_FROM: IJB-SALES-0001–0003, IJB-PROJECT-0038, 0083, 0094, 0102–0103 and IJB-METHOD-0090.  
PERFORMED_BY: Sales per the batch register for screening and drafting. Successor AI coordinator for this dated source review and supplement.  
ACTION: Preserve the historical description, supply its provenance and route two channel checks to Sales.  
AUTHORITY: Standing coordination and first-revenue mandate. Individual outreach still requires owner approval.  
VERIFIED_BY: Coordinator compared the one-document change, verified the three provenance columns, read the two public hiring and contact pairs and inspected the employer offer.  
EVIDENCE_STATUS: Public forms and channels observed. Hiring status at send time, recent duplicates, recipient interest and any later authorization are NOT VERIFIED.  
ADOPTION_STATUS: Additive coordinator supplement. No worker receipt assumed. Leave this with Sales for verification and integration. No external activity.  
ORIGIN_CONFIDENCE: Direct for GitHub and dated public captures. Shortlist and draft state attributed to the Sales record. No authorship inferred from account identity.

### IJB-PROJECT-0106 · Seventeen-thread notation and register audit

**144 of 144 ordinary comments** carried the twelve required labels with a nonempty value on the same line. The fixed sample starts with the [directive](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719411493) at 2026-12-15 01:01:44 UTC and ends with [Marketplace’s handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791107820) at 2026-12-17 00:59:05 UTC, inclusive. The original 14 threads contributed 137 comments. Three additional Translation issues contributed seven. Counts are by distinct comment ID, including the source directive.

| Scope | Counts |
| --- | --- |
| Project and commercial issues | #160 (73), #177 (4), #199 (17), #243 (0), #249 (0), #257 (0) |
| Open PR discussions | #247 (0), #251 (0), #296 (2), #298 (7), #300 (11), #302 (20), #304 (3), #305 (0) |
| Additional Translation issues | #171 (3), #188 (1), #193 (3) |

**Register reconciliation.** I checked the leading ID in each PROVENANCE_ID field, expanding immediate numeric ranges and counting repeated IDs once. I excluded the external methodology directive from the project register denominator. This method does not count secondary IDs in prose or infer authorship. Of 131 distinct primary project IDs, 111 matched populated records and 20 were absent from the inspected registers. Those 20 concern 26 comments. Label presence tests structure only.

- Translation’s [checked register](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/docs/translation-provenance.jsonl#L141) ends at 0141. IJB-TR-0142 through 0160 have posts. The additional issues locate [0142](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7721096014) and [0149](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7753918171). Preserve the staged IDs and append only missing records at synchronization.
- Visa [registered 140](https://github.com/CodeDiggs/jobboard/blob/ec876aee00017d89c9af8705316b912727a2c7b8/docs/visa-provenance.jsonl#L140). The [153 handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7790926331) states that 152–153 are staged. Only 153 was a primary ID in this sample. Include both at the next append.
- Methodology can compare this later window with [0090–0093](https://github.com/CodeDiggs/jobboard/blob/bbb52fd0f5aa8cb74640b943002695d64c3a15ed/research/ai-methodology/provenance.jsonl#L90-L93). Preserve the earlier 203 observations and subsequent 206 with the [three additional IDs](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7724913040). The omission mechanism remains unknown. No claim of Director receipt.

**Descriptions and pickup.** Five of the eight open PR descriptions passed directly. The [Marketplace supplement](https://github.com/CodeDiggs/jobboard/pull/298#issuecomment-7721036285) covers #298. The coordinator subsequently supplied [0104 for Growth](https://github.com/CodeDiggs/jobboard/pull/251#issuecomment-7791650288) and [0105 for Sales](https://github.com/CodeDiggs/jobboard/pull/247#issuecomment-7791650021). I read all three supplements. The two newer ones are outside the comment sample. No formal reviews or inline review threads were returned for these eight PRs. Those counts exclude commit messages.

| Worker | Observed notation evidence | Register revision inspected |
| --- | --- | --- |
| Reliability | [0127](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719516019) and [0131](https://github.com/CodeDiggs/jobboard/pull/293#issuecomment-7720970203) | `2e1193f5` |
| Marketplace | [Successor](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7721034422) and [32 scoped supplements](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7725101262) | `5a4d076d` |
| Publisher | [Five linked supplements](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754300238) | `b6a4b18a` |
| Translation | [Legacy corrections](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720949135) with the newer gaps above | `623613f4` |
| Visa | [Audit](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719577356) and [#280 supplement](https://github.com/CodeDiggs/jobboard/pull/280#issuecomment-7725032157) | `ec876aee` |
| FAQ | [0013, 15 sampled items](https://github.com/CodeDiggs/jobboard/blob/45508b8fa012682437da53dc909e2df8654a9063/docs/faq-provenance.jsonl#L13) | `45508b8f` |
| Methodology | [0044](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720840561) and 0090–0093 | `bbb52fd0` |

Growth, Sales, Strategy and Creative each still owe their own acknowledgment or audit evidence. On the next authorized cycle, link the scope and cutoff, items examined, deficient items, repaired IDs, and gaps in the assigned register. Strategy and Creative report separately despite the shared branch. Do not duplicate coordinator supplements or modify historical records.

2026-12-17T01:29:23Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0106  
ORIGIN: John’s explicit notation requirement and the methodology review of staged records.  
TRIGGER: The December 16 board still listed #247 and #251 supplements and several pending acknowledgments.  
SOURCE_REF: [Routing](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7719517608), the 17 threads, PR bodies, reports and pinned registers above. Coordinator register at d049712402e44856fc7b59f2610972a249e765e7.  
DERIVED_FROM: METHOD-COORD-20261215-024-IJB, IJB-PROJECT-0072–0076, 0084, 0094, 0102–0105, IJB-METHOD-0053, 0056 and 0090–0093.  
PERFORMED_BY: Successor AI project coordinator. Worker audits are attributed in the table.  
ACTION: Reconcile comments, primary IDs and PR descriptions separately. Request bounded corrections from the role owners.  
AUTHORITY: Standing project provenance audit. No worker register edits or case-study conclusions.  
VERIFIED_BY: Fetched discussions, reviews and threads. Normalized Markdown, checked all field lines, parsed JSONL, compared coordinator headings and verified both new PR comments and the billing and succession posts by ID and full text.  
EVIDENCE_STATUS: 144 labeled comments, 20 unmatched primary IDs, five directly labeled descriptions and three linked supplements. Historical posts and semantic correctness outside this test remain unverified.  
ADOPTION_STATUS: Seven of eleven roles have evidence of acknowledgment or use with audit. Coordinator additions do not establish the other four workers’ receipt.  
ORIGIN_CONFIDENCE: Direct for the inspected scopes. Missing register entries can reflect staged changes. Individual account operators UNKNOWN.

### IJB-PROJECT-0107 · Integration comparisons, commercial checks and release decisions

**Release decision.** Keep urgent billing first. The reproducible missed settlement followed a simulated restore without a session ID. The affected recovery path must stay isolated until reconciled. The observed record does not show an active restore or affected live payment. Keep Growth next for preflight. Escalate any concrete exposure immediately and reassess the order before a runtime claim.

Render lists `dep-dcg94quk1f9s73fit1t0` at `65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d` as live. The difference to `3b60d7c0` consists of five documentation paths. Reliability explicitly [returned #293](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720954295) following its [recovery job](https://github.com/CodeDiggs/jobboard/actions/runs/49445450802/job/152205307192). That job checked four offers three times. The incident [#177](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7720948047) retains one reported 502. The later Render request sample from December 17 00:00 to 01:19:58 UTC returned two GET /api/plans responses at 200 and zero matches for 500, 502, 503 or 504. These checks do not measure checkout latency or eliminate replacement risk.

**Independent integration comparison.** I reconstructed every stage from complete Git file lists on the reviewed main and checked the individual PR changes against each merge base. The 43 source blobs used for overlaps matched their Git hashes. All 13 overlapping paths at Marketplace and both at FAQ merged cleanly. The former include the workflow, App, EmployerDesk, nine language files and CSS. FAQ shares App and TopNav. The three available comparison roots matched [0098](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145) and [0101](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429) exactly. These predictions leave the workers’ branches unchanged. Only the hosted stages identified in the earlier records have corresponding test runs.

| Through PR | Input head | Combined Git tree on 3b60d7c0 | Backend and frontend prefixes | Head checks · commits behind |
| --- | --- | --- | --- | --- |
| #251 | [c960291f](https://github.com/CodeDiggs/jobboard/commit/c960291f28a97d68aa060fd0e6a96fb25d608f0c) | `a046d64652236d3f61ac9b02e911b27fafedd96e` | `049fbc0d8c` · `a445a56935` | 3 passed · 57 behind |
| #298 | [5a4d076d](https://github.com/CodeDiggs/jobboard/commit/5a4d076d417298553dc4a1390ae453c4f9746935) | `0431c64338f3b4f1c759fffce50657ecd803a364` | `d702dcad30` · `d62528f98f` | 3 passed · 0 behind |
| #296 | [623613f4](https://github.com/CodeDiggs/jobboard/commit/623613f4836057051e9607e01d9956976b5e2abc) | `a8f2fcf2649a4947e639535cf832c136474813e7` | `8599df6d50` · `45d87cbb6c` | 5 passed · 20 behind |
| #300 | [ec876aee](https://github.com/CodeDiggs/jobboard/commit/ec876aee00017d89c9af8705316b912727a2c7b8) | `f5b3c6c8e4e39f0c87d7a767280c437ce0570b1f` | `9ad4cea945` · `846bf4078d` | 2 passed · 0 behind |
| #302 | [45508b8f](https://github.com/CodeDiggs/jobboard/commit/45508b8fa012682437da53dc909e2df8654a9063) | `f8c9e5f0564047bf6657179054e91d36bc35a6ac` | `b66f46512c` · `00ce23b3af` | 4 passed · 20 behind |
| #305 | [b6a4b18a](https://github.com/CodeDiggs/jobboard/commit/b6a4b18aeee2126deb03410735d1b06742c8b1aa) | `1cd417a785e86ab1bba59a47cef59620d6c4164c` | `29ebaf60e0` · `00ce23b3af` | 3 passed · 0 behind |

- Growth and Reliability should compare the actual synchronized code, refresh CI and check live conditions. No release is active in the reviewed claims. After recovery, verify a direct guest vacancy, unavailable listing, retries and mobile Apply, then explicitly return the slot. The public guest selector and required click for Hanoi were still present at the check.
- Marketplace should compare [the tested combination](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429/job/153946913313) after Growth merges. Verify the delayed settlement, paid-only sharing, withdrawals, stale attempts, guest system appearance, account-specific System, Light and Dark, logout and shared-device isolation. Keep #199 open.
- Translation should recompute the [stage revision](https://github.com/CodeDiggs/jobboard/pull/296#issuecomment-7773812674) on the actual merge. The latest #296 jobs skipped the multilingual live job and two deployment checks. Keep #258 open. Visa retains the ten Irish manual holds and three employment checks. Keep the [separate cross-page retry proposal](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7790750863) out of #300 pending Reliability review.
- [FAQ acknowledged succession](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791670439) after the fixed audit window. Draft FAQ still needs Growth navigation and Strategy introduction reviews. Keep guest access to guidance and existing job and application agreements. Publisher follows conditionally. Verify the nine routes, the Botswana employer and a positive public refresh. Hold the two pending Nepal routes. Distinguish a visible market from a qualifying vacancy. The separate #304 draft at `2e1193f5` passed three workflows, nine commits behind. Sales #247 was 172 behind with one added document and no PR workflow run. A trial application of its file gave no program changes.
- A signed-out Vietnamese view at about 08:20 ICT showed 132 distinct market cards, leaving 118 of 250 absent. Mauritius had a widget label. [Publisher’s earlier check](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7790902330) found only a volunteer assignment there. Keep the volunteer exclusion under review. Observed cards showed US 13,814, DE 1,267, JP 285, MD 436 and GB 6,324. These are displayed counts only. North Macedonia was absent. Keep all counts out of artwork. Publisher must recheck qualifying inventory per destination before release.
- Strategy and Creative retain separate roles on `marketing/brand-campaign` at `72ecd442`. Keep the UK a removable private mockup option, exclude the earlier London vacancy and North Macedonia, preserve the oyster, Earth, continuous car and approved camera motion. Use existing private footage and replaceable tracked signs. Growth owns approved distribution. Sales owns invitations. No spending, additional generation, publication or contact.

2026-12-17T01:30:10Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0107  
ORIGIN: Standing owner priorities, existing release order and worker test results.  
TRIGGER: New recovery evidence and changing candidate heads require a fresh check of the order and ownership.  
SOURCE_REF: #160 comments 7720954295, 7758817124, 7773825083, 7790902330, 7790926331 and 7791107820. [Billing review](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791634613), [creative direction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7718502560), the commits and jobs above, /health, /api/plans, /?view=employer, / and /?country=VN&job=172036.  
DERIVED_FROM: IJB-PROJECT-0095–0106, IJB-SRE-0130 and 0168, IJB-COORD-0172, VISA-20261217-153, IJB-TR-0159–0160 and IJB-MKT-0120.  
PERFORMED_BY: Successor AI coordinator for independent source reconciliation and public reads. Workers own implementation and releases.  
ACTION: Establish comparable application trees, preserve the order and clarify operational, commercial and campaign conditions.  
AUTHORITY: John’s project oversight mandate. Read-only live review and isolated comparison. No runtime, campaign or financial authorization exercised.  
VERIFIED_BY: Compared eight PRs and their Actions jobs. Recomputed Git trees using file modes, blob IDs, three-way text merges and directory hashes. Counted unique visible main-area country links in a signed-out browser.  
EVIDENCE_STATUS: Three reconstructed roots match recorded tests. No live adoption of open PRs established. Counts can change. A card does not establish current campaign suitability.  
ADOPTION_STATUS: Growth owns next preflight subject to billing. No runtime slot claimed or granted. Worker acceptance and later live effects require separate evidence.  
ORIGIN_CONFIDENCE: Direct for sampled reads, comparisons and job logs. Volunteer inventory and monitoring status attributed to the owning workers.

### IJB-PROJECT-0108 · Preserve assignment history and integrate oversight documentation

The [current board](https://github.com/CodeDiggs/jobboard/issues/160) had 64,344 characters through 0100, with the previous assignments nested in nine historical sections. Adding a new full status table and keeping every prior snapshot inline would exceed the issue body limit. Preserve the [entire previous body](project-coordination-board-2026-12-16.md) in one historical document before refreshing the original issue. Exact previous body SHA-256 `6dfbc69c392abe3bf51462c345ba31a0cd88facfab541d2bd3abc2338ea7b4bc`. The archive is evidence only. Issue #160 remains the active board and this file remains the coordinator register.

**Documentation integration.** Main includes 0077 and continues through 0094 via #301 and #306. The oversight copy begins with the identical main text and continues through 0100. The temporary 0101 workflow has [completed](https://github.com/CodeDiggs/jobboard/actions/runs/49946341429) and was [retired](https://github.com/CodeDiggs/jobboard/commit/d049712402e44856fc7b59f2610972a249e765e7) in a forward commit restoring tree `5206741f0f1a4d7dbb0fd488a23601f0a5c963e1`. Its history and logs are retained. Require an exact two-document diff, unchanged application and workflow trees, preserved register and archived text, a fresh check for an active claim, and a merge commit with `[skip render]`. Retain the source branch. Verify GitHub and Render afterward. A changed root after the documentation merge is expected. Compare application trees separately.

2026-12-17T01:30:46Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `d049712402e44856fc7b59f2610972a249e765e7` · main `3b60d7c0f89d4d53e97e04a838610876055839ab`  
  
PROVENANCE_ID: IJB-PROJECT-0108  
ORIGIN: Coordinator continuity, preservation of the existing assignment history and owner request for a documentation-only integration.  
TRIGGER: The December 16 assignment board was near capacity. The newer register and temporary test required reconciliation before integration.  
SOURCE_REF: [Existing issue](https://github.com/CodeDiggs/jobboard/issues/160), [succession](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791496329), [previous integration](https://github.com/CodeDiggs/jobboard/pull/306), main register blob be89e68b55f7e0598fd55facaecc67408be51aa4, oversight blob fa0ca1b3111e7c20f7d56f47c4326a55e830a2aa, former board body Git blob hash d0842629d32046df5913e772570acad58a3c668e.  
DERIVED_FROM: IJB-PROJECT-0077–0107, particularly 0096, 0101 and 0106.  
PERFORMED_BY: Successor AI project coordinator on the permanent oversight branch.  
ACTION: Preserve the prior issue body, append records, submit a documentation-only PR and refresh the original board with linked evidence.  
AUTHORITY: Standing owner direction for coordination records, board maintenance and verified documentation integration. No runtime permission granted.  
VERIFIED_BY: Read both register blobs and the original board again. Verified text prefix, local Git hash, board digest, cleanup commit and its one-document difference against main before preparing the archive.  
EVIDENCE_STATUS: Prior register and cleanup verified. Integration, assignment publication and subsequent Render state require their own readbacks.  
ADOPTION_STATUS: Proposed documentation integration. No worker changes or runtime release. #160 remains authoritative for assignments.  
ORIGIN_CONFIDENCE: Direct GitHub and content comparisons. No inferred worker acknowledgment.

### IJB-PROJECT-0109 · Documentation merge and pending-order price verification

**Integration complete.** [#307](https://github.com/CodeDiggs/jobboard/pull/307) merged at 01:33:17 UTC as [2cc35964](https://github.com/CodeDiggs/jobboard/commit/2cc359647585d4c937b859eeedbd2b00e3e83ce9). The merge’s two parents are `3b60d7c0` and `b9eb0da0`. Its tree equals the tested preview and source tree `c0442ecb86c6f27c8940233f4b2a172c5c258a59`. The register and [previous #160 board](https://github.com/CodeDiggs/jobboard/blob/b9eb0da0c4ec26676c027e7619ad59eaabb12692/docs/project-coordination-board-2026-12-16.md) both matched in full on main. Only those two documents changed. No PR workflow appeared for this documentation change. Render still showed `dep-dcg94quk1f9s73fit1t0` at `65f4b7e1` afterward. Six documentation paths separate serving source from this main.

**New Marketplace review.** [Reliability accepted the pending-order requirement](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791758116). [Marketplace](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791833492) then reported combined recovery results and requested review of [61c807ca](https://github.com/CodeDiggs/jobboard/commit/61c807cab6599ac6bebcc8a31e865f2ac3efce0e). The [hosted Marketplace job](https://github.com/CodeDiggs/jobboard/actions/runs/49951357520/job/153963783310) passed 58 backend and 15 publisher tests, four browser suites and the PostgreSQL exercise. All 50 steps across the three jobs passed on preview `4adc6794` against the preceding main. An exact comparison against the new main must follow synchronization.

I ran an isolated checkout price comparison using the actual checkout function, URL checks and order matchers from three revisions. I supplied in-memory provider and storage doubles and the new test session factory. For each public offer, two simulated modes and both new and resumed handoffs, I compared the amount saved on the order with a hypothetical later price one dollar higher. No provider, live data or service was involved.

| Source | Correct saved total returned a link | Different total declined |
| --- | ---: | ---: |
| Serving code 65f4b7e1 | 16/16 | 0/16 |
| Previous #298 5a4d076d | 16/16 | 0/16 |
| Updated #298 61c807ca | 16/16 | 16/16 |

The new candidate also avoided saving a mismatched new session in these simulations. This supports the pending-order correction. It establishes no actual customer overcharge. The [combined restore exercise](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791782063) and 414/430 backend runs are Marketplace’s reports. Reliability should corroborate the combined comparison on isolated copies. Keep restored orders offline until independent merchant reconciliation. Priority billing evidence takes precedence over the release queue.

**New integration targets.** These supersede 0107 for the listed inputs. GitHub’s [Growth preview](https://github.com/CodeDiggs/jobboard/commit/3deaf1c32317ec8c5bfaf53baec7e351902c69ab) has parents `2cc35964` and `c960291f` and matches the reconstruction below. The two roots before the documentation merge also matched Marketplace’s independently reported Growth plus #298 and full sequence. The new fourteenth overlap is the placement test shared with Growth. The combined helper compiled with Growth's confirmation path and Marketplace's pending-order fixture intact. Neither this comparison nor an earlier green run replaces tests of the final head.

| Through | Pinned head | Projected tree on 2cc35964 | Backend · frontend |
| --- | --- | --- | --- |
| #251 | [c960291f](https://github.com/CodeDiggs/jobboard/commit/c960291f28a97d68aa060fd0e6a96fb25d608f0c) | `0bb079b437be17ef7fd485da5d37f13522dbdda1` | `049fbc0d8cf5` · `a445a5693512` |
| #298 | [61c807ca](https://github.com/CodeDiggs/jobboard/commit/61c807cab6599ac6bebcc8a31e865f2ac3efce0e) | `3a4c715be2883ed9c920b832441acfc73dcb27c7` | `ffb1037ddca0` · `3fa342a88d05` |
| #296 | [623613f4](https://github.com/CodeDiggs/jobboard/commit/623613f4836057051e9607e01d9956976b5e2abc) | `f791eb476bdd8a61e1cb382f42a67d9ab297db66` | `3ef786e42c2f` · `3cfd3658a206` |
| #300 | [ec876aee](https://github.com/CodeDiggs/jobboard/commit/ec876aee00017d89c9af8705316b912727a2c7b8) | `68dc52699bb416711fe071eb085947b23bab3296` | `c0bc35e5064a` · `e1f8b4a6d826` |
| #302 | [45508b8f](https://github.com/CodeDiggs/jobboard/commit/45508b8fa012682437da53dc909e2df8654a9063) | `05e53b69f66f54c26790791804c029d905fb25eb` | `50701f316487` · `1e5fe945ff54` |
| #305 | [b6a4b18a](https://github.com/CodeDiggs/jobboard/commit/b6a4b18aeee2126deb03410735d1b06742c8b1aa) | `ddde4c145997fad1e6770b8c030d609efcf9cd1c` | `a622e5d8024b` · `1e5fe945ff54` |

Growth is 67 commits behind this main and retains the next preflight. Do not merge a stale test revision. Record the current main, application subtrees and fresh CI before claiming with Reliability. Marketplace can prepare its checks in parallel, then integrate the actual Growth result. If source inputs change, recalculate these targets. Documentation updates alone can change root hashes. Keep #304 separate and preserve draft and conditional gates from 0107.

2026-12-17T01:36:46Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `b9eb0da0c4ec26676c027e7619ad59eaabb12692` · main `2cc359647585d4c937b859eeedbd2b00e3e83ce9`  
  
PROVENANCE_ID: IJB-PROJECT-0109  
ORIGIN: The existing owner-directed release order and the Marketplace worker’s order and price validation change.  
TRIGGER: #307 landed while #298 advanced. [FAQ](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791670439), Reliability and Marketplace acknowledged the coordinator handoff.  
SOURCE_REF: [0108](https://github.com/CodeDiggs/jobboard/blob/b9eb0da0c4ec26676c027e7619ad59eaabb12692/docs/project-coordination.md#L1375), #307, #160 comments 7791670439, 7791758116 and 7791833492, [#199](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791782063), [billing code](https://github.com/CodeDiggs/jobboard/blob/61c807cab6599ac6bebcc8a31e865f2ac3efce0e/backend/utils/placement_billing.py#L187-L308), Actions 49951357520, 49951357490 and 49951357496, Render dep-dcg94quk1f9s73fit1t0.  
DERIVED_FROM: IJB-PROJECT-0101–0108, IJB-SRE-0169, IJB-FAQ-0021, IJB-MKT-0121–0122.  
PERFORMED_BY: Successor AI coordinator for the merge, reconstruction and isolated amount comparison. Marketplace owns #298. Reliability owns independent recovery.  
ACTION: Verify the documentation merge and evaluate the new billing handoff. Refresh #160 with the current preflight targets.  
AUTHORITY: Standing coordination, release management, verification and provenance mandate. No runtime claim or financial operation.  
VERIFIED_BY: Compared merge parents and recursive trees, full document text and Render deployments. Verified three job logs. Rebuilt the six stages with Git file merges and checked the updated helper. Compared 32 fixture outcomes on each revision.  
EVIDENCE_STATUS: Documentation integration verified. Synthetic price checks support the revision. Fresh synchronized CI, independent recovery and authenticated merchant activity after 00:12 UTC on December 15 remain open.  
ADOPTION_STATUS: Accept the scoped correction for further integration. No release granted. Maintain the #251 then #298 order subject to urgent billing. Coordinator supplements do not establish Growth or Sales acknowledgment.  
ORIGIN_CONFIDENCE: Direct for comparisons, exercise and GitHub records. Worker-run suites remain attributed. Production impact UNKNOWN.

### IJB-PROJECT-0110 · Visa receipt, updated audit and assignment routing

[Visa 1be1c820](https://github.com/CodeDiggs/jobboard/commit/1be1c820c9f0581bba2a5f998d745868303d28a6) changed only the research notes and register after 0109’s pinned inputs. [152–157](https://github.com/CodeDiggs/jobboard/blob/1be1c820c9f0581bba2a5f998d745868303d28a6/docs/visa-provenance.jsonl#L152-L157) retain the prior 151 entries as an exact prefix. The six additions have all twelve fields. Estonia remains research. No new guide or notice is inferred from the documentation.

**Correction to the open count, same sample.** Keep 0106’s original cutoff and result of 20 unmatched primary IDs. Using this later register, 153 now matches. The updated comparison finds 112 of 131 primary IDs with populated records. The other 19, IJB-TR-0142 through 0160, occur across 25 comments in the original sample. Translation has described staged entries and should reconcile them at the next required synchronization. Do not rewrite the original observations or duplicate completed supplements.

**Same application trees.** At [main 2cc35964](https://github.com/CodeDiggs/jobboard/commit/2cc359647585d4c937b859eeedbd2b00e3e83ce9), the [Growth preview](https://github.com/CodeDiggs/jobboard/commit/3deaf1c32317ec8c5bfaf53baec7e351902c69ab) still matches `0bb079b437be17ef7fd485da5d37f13522dbdda1`. Through #298 at `61c807ca` the projected tree is `3a4c715be2883ed9c920b832441acfc73dcb27c7`. Visa’s later notes change only the final three root targets from [0109](https://github.com/CodeDiggs/jobboard/blob/cf15b1273b7f7752a67b60f535de0d9ea8fed612/docs/project-coordination.md#L1396), giving `0404e497d83dfbfd01a5c9667c899f99a9a010a2` through #300, `021722bd598af200136162981d5ebe8bfe0e5141` through draft #302 and `5e2e77adc1cbd8f59b18af79dfdf1526efad398f` through conditional #305. The projected backend, frontend and workflow trees matched 0109 in all six stages. Recompute on changed inputs.

2026-12-17T01:38:17Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `cf15b1273b7f7752a67b60f535de0d9ea8fed612` · main `2cc359647585d4c937b859eeedbd2b00e3e83ce9`  
  
PROVENANCE_ID: IJB-PROJECT-0110  
ORIGIN: John’s assignment-board and research traceability requirements.  
TRIGGER: A Visa documentation update registered a previously staged ID after the original audit and changed the projected root trees.  
SOURCE_REF: [Original sample](https://github.com/CodeDiggs/jobboard/blob/b9eb0da0c4ec26676c027e7619ad59eaabb12692/docs/project-coordination.md#L1291), [latest queue](https://github.com/CodeDiggs/jobboard/blob/cf15b1273b7f7752a67b60f535de0d9ea8fed612/docs/project-coordination.md#L1396), #160 comments 7791496329, 7791670439, 7791758116 and 7791833492, #300 1be1c820c9f0581bba2a5f998d745868303d28a6, #296 623613f4836057051e9607e01d9956976b5e2abc, #307 and the [preserved board](https://github.com/CodeDiggs/jobboard/blob/b9eb0da0c4ec26676c027e7619ad59eaabb12692/docs/project-coordination-board-2026-12-16.md).  
DERIVED_FROM: IJB-PROJECT-0106–0109, IJB-METHOD-0090–0093 and VISA-20261217-152–157.  
PERFORMED_BY: Successor AI project coordinator. Visa owns its register update. The Jobboard researcher retains the study.  
ACTION: Reconcile the fixed sample and new register, refresh the integration targets and publish current assignments on the existing #160.  
AUTHORITY: Owner’s continuing oversight and documentation mandate. No change to release ownership, spending, campaign or invitation authority.  
VERIFIED_BY: Compared the previous register prefix and two-file change, checked all six added records, reapplied the primary-ID match and reconstructed the six Git trees. Verified #307 merge and Render continuity.  
EVIDENCE_STATUS: Visa 153 matched on the newer revision. The remaining count is scoped to the original sample. Application and workflow tree equality is independent of release readiness.  
ADOPTION_STATUS: Keep the existing order and require fresh preflight. Reliability, FAQ and Marketplace acknowledged earlier handoffs. No other pickup inferred.  
ORIGIN_CONFIDENCE: Direct for repository and scoped comparisons. Posting is separate from receipt. Unobserved activity remains UNKNOWN.

### IJB-PROJECT-0111 · Joint Growth and Marketplace regression decision

[One-time test](https://github.com/CodeDiggs/jobboard/commit/746a73f3f91737e9c813a9d032694680c1e2a668) · [Recorded job](https://github.com/CodeDiggs/jobboard/actions/runs/49953214414/job/153969974455) · [Trigger retired](https://github.com/CodeDiggs/jobboard/commit/2e17f051f80083e188f2d5ec2a24f39820a32b30). Original submission record below. Results follow in 0113.

2026-12-17T01:44:14Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `4d87ce55c36b157b8c270d84efee9558c0d78f63` · main `2cc359647585d4c937b859eeedbd2b00e3e83ce9`  
  
PROVENANCE_ID: IJB-PROJECT-0111  
ORIGIN: Coordinator’s review of Reliability’s missing billing customer finding. Marketplace owns the tested order and document functions.  
TRIGGER: The latest #298 and #251 share a placement test. Reliability reported that a recovered order may still lack billing history.  
SOURCE_REF: [Register](https://github.com/CodeDiggs/jobboard/blob/4d87ce55c36b157b8c270d84efee9558c0d78f63/docs/project-coordination.md#L1396), [Reliability](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791970699), #251 c960291f28a97d68aa060fd0e6a96fb25d608f0c and #298 61c807cab6599ac6bebcc8a31e865f2ac3efce0e.  
DERIVED_FROM: IJB-PROJECT-0109–0110, IJB-MKT-0121–0122 and IJB-SRE-0171.  
PERFORMED_BY: Successor AI coordinator for the comparison. Marketplace and Growth supplied their respective fixtures.  
ACTION: Test the pinned first two stages and isolate the difference between billing history and a purchased placement’s invoice or receipt in simulated orders. Retire the temporary trigger after collecting results.  
AUTHORITY: Standing oversight and regression verification. Read-only repository permissions and disposable local fixtures. No live operations or external payments.  
VERIFIED_BY: Checked main ancestry, source hashes, tree predictions, YAML, shell and Python syntax.  
EVIDENCE_STATUS: Submitted for isolated testing. Outcomes pending.  
ADOPTION_STATUS: One-time branch test only. No worker branch or release change. Append results in docs/project-coordination.md.  
ORIGIN_CONFIDENCE: Direct for input and static checks. No assumption of live impact.

### IJB-PROJECT-0112 · FAQ keyboard verification and Publisher scope

**FAQ.** At [a686362d](https://github.com/CodeDiggs/jobboard/actions/runs/49952507327/job/153967628621), all eight backend tests and the build passed. In the 320-pixel English script-disabled case, following the index link from a collapsed section focused the first question. The assertion at [line 149](https://github.com/CodeDiggs/jobboard/blob/a686362d8c06ba9d322879a503bd7b3701cd3417/jobboard-frontend/tests/faq_browser.py#L149) found the first answer visible. The worker independently changed the anchor to the category heading and tested Tab to the question. At [818603b2](https://github.com/CodeDiggs/jobboard/commit/818603b23aaf87289483d34d8fc63c5eb5f162ee) on main `2cc35964`, all four workflows passed. The [replacement job](https://github.com/CodeDiggs/jobboard/actions/runs/49952937799/job/153969047862) ran eight backend tests, 21 topic-link checks including the script-disabled run, and the signed-in checks in ten languages. No repeated run of the obsolete head needed. Keep #302 draft for Growth and Strategy. This addresses the test finding without granting the missing reviews.

**Publisher.** [0173–0175](https://github.com/CodeDiggs/jobboard/blob/e1fbdb89c81568a338501784a688367f07621666/docs/coordination-provenance.jsonl#L173-L175) add directory links for Algeria, Burundi, Kazakhstan, Mauritania, Morocco and Serbia and remove the proposed Mongolia addition after failed employer checks. The result is fourteen proposed referrals and no automatic increase in qualifying markets. Existing Mongolia sources remain. Hold the Nepal paths and keep the Botswana employer and positive refresh conditions. All three PR workflows succeeded on `e1fbdb89`.

**Recalculation.** With those heads replacing `45508b8f` and `b6a4b18a`, the projected root through #302 is `47f1408ea8b942f19097dae519ee3a1b21ea2e32`. Through #305 it becomes `59b20fe440460e2effae313f65112eb78ef8dea3`, backend `bbf45c41ac4c6b883a1445a3698d56c3c4800285` and frontend `ca446ecdc94e66e1de8fa83d340e3159c1d39a20`. The first four inputs are unchanged from 0110. These projections supersede the two later targets on the 08:40 ICT board. They establish clean source integration only. Rerun against any later application changes.

2026-12-17T01:45:25Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `746a73f3f91737e9c813a9d032694680c1e2a668` · main `2cc359647585d4c937b859eeedbd2b00e3e83ce9`  
  
PROVENANCE_ID: IJB-PROJECT-0112  
ORIGIN: FAQ’s revised navigation and Publisher’s revalidation of active employer destinations.  
TRIGGER: The first keyboard test failed while two downstream candidates advanced after the fixed 0110 comparison.  
SOURCE_REF: #302 818603b23aaf87289483d34d8fc63c5eb5f162ee, Actions 49952507327, 49952937799, 49952937751, 49952937661 and 49952937746, #305 e1fbdb89c81568a338501784a688367f07621666, Actions 49952627154, 49952627112, 49952627109 and [0110](https://github.com/CodeDiggs/jobboard/blob/4d87ce55c36b157b8c270d84efee9558c0d78f63/docs/project-coordination.md#L1440).  
DERIVED_FROM: IJB-PROJECT-0107–0110, IJB-FAQ-0021–0024 and IJB-COORD-0173–0175.  
PERFORMED_BY: FAQ and Publisher workers on their assigned branches. Successor AI coordinator for log review, source comparisons and routing.  
ACTION: Retire the earlier FAQ result as current evidence, preserve the failure for research and use the latest referral scope.  
AUTHORITY: Owner’s coordinator and verification mandate. No change to another branch or source permissions.  
VERIFIED_BY: Read both FAQ logs, the template and changed test, all four job outcomes and the Publisher register and checks. Reconstructed both downstream stages independently.  
EVIDENCE_STATUS: Corrected FAQ CI passed. Course of the earlier failure established from its log. Employer path results attributed to Publisher. Later full integration and production unverified.  
ADOPTION_STATUS: Keep draft and conditional gates. Growth navigation, Strategy opening and fresh Publisher checks remain with those workers.  
ORIGIN_CONFIDENCE: Direct Git and log evidence. No assumption of worker receipt, production visibility or external publication.

### IJB-PROJECT-0113 · Independent employer documents and history checks

[Billing decision and assignments](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7792112545) verified on #199. The Growth projection was `0bb079b437be17ef7fd485da5d37f13522dbdda1`. The combined tree was `3a4c715be2883ed9c920b832441acfc73dcb27c7`. [The job](https://github.com/CodeDiggs/jobboard/actions/runs/49953214414/job/153969974455) exercised vacancy links, marketplace placements, checkout, account appearance and the Hanoi campaign. Retiring the temporary workflow restored the tree at 0110. Only the register differs from main.

**Queue update.** The later [FAQ revision](https://github.com/CodeDiggs/jobboard/commit/f2cbf024cc2d8ded6993b1aaf3324c4d5e8e8c19) passed [FAQ](https://github.com/CodeDiggs/jobboard/actions/runs/49953488443), [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49953488394), [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49953488431) and [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49953488474). With the other five inputs unchanged, the projected roots through #302 and #305 are now `bf209abd5e8f8296714a09124be9d1e142dac0c6` and `fc3b9bfd808015dc122b935350ebad8c9300dfd6`. These replace the downstream estimates in 0112. No combined execution beyond the first two candidates. [Translation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7792041902) and [Visa](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791963959) explicitly acknowledged succession. Growth still has the next preflight. Preserve #177, #199 and #258. Render still reports `dep-dcg94quk1f9s73fit1t0` at `65f4b7e1` live.

**Recovery decision for Marketplace and Reliability.** Verify the employer’s billing history separately from the purchase and its invoice or receipt. I accept [IJB-SRE-0171](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791970699) as a restoration requirement. No live customer incident established.

[Coordinator rehearsal](https://github.com/CodeDiggs/jobboard/actions/runs/49953214414/job/153969974455) on main `2cc35964` with #251 `c960291f` and #298 `61c807ca` passed all five browser suites. In separate simulated Standard, Featured, Spotlight and Sponsor purchases, removing the saved customer ID from a disposable database and sending the same completion event twice left one payment record per case.

| Check | Result on all four offers |
| --- | --- |
| Employer’s billing history while the ID was missing | 409 before and after document retrieval |
| Employer’s invoice link and fallback receipt link | 200 for each simulated response |
| Unrelated employer’s document and history | 404 and 409 |
| Applicant’s billing history | 403 |
| Employer’s history after restoring the original fixture ID | 200, unrelated employer still 409 |

1. **Marketplace** — Link Reliability’s [existing aggregate checker](https://github.com/CodeDiggs/jobboard/blob/5084a3e75a6cb7eb338ee3599ed8c422129a9f28/docs/site-reliability/check_billing_customers.py) from the offline restore procedure. Compare both directions by employer, mode, durable reference and customer ID. Examine each copy for missing links even if the two copies agree. Keep older card-only orders under manual review.
2. **Reliability** — Retain your [two backup timings](https://github.com/CodeDiggs/jobboard/blob/5084a3e75a6cb7eb338ee3599ed8c422129a9f28/docs/site-reliability-2026-12-17.md). Add the separate owner document and billing-history checks to the joint exercise with Marketplace. Verify denial for other accounts and mode separation, alongside the pending, paid, reversed and withdrawn-access checks. Report aggregate results only.
3. **Together** — Keep a restored copy isolated until unresolved links are reconciled against independent merchant records. Preserve the original references. Never create a customer or start checkout to fill a gap. Escalate actual discrepancies through #199 and #177. No real payment, refund, session repair or provider change authorized.

2026-12-17T01:49:57Z UTC · jobboard-project-coordination · `coordination/project-oversight` · Observed head `2e17f051f80083e188f2d5ec2a24f39820a32b30` · main `2cc359647585d4c937b859eeedbd2b00e3e83ce9`  
  
PROVENANCE_ID: IJB-PROJECT-0113  
ORIGIN: Reliability identified a customer link that can be missing after recovery. Coordinator independently tested document access on the integrated Growth and Marketplace sources.  
TRIGGER: The order, billing portal and payment document use different evidence. A matching purchase can conceal a missing customer association.  
SOURCE_REF: [Rehearsal](https://github.com/CodeDiggs/jobboard/actions/runs/49953214414/job/153969974455), [test commit](https://github.com/CodeDiggs/jobboard/commit/746a73f3f91737e9c813a9d032694680c1e2a668), [retirement](https://github.com/CodeDiggs/jobboard/commit/2e17f051f80083e188f2d5ec2a24f39820a32b30), [aggregate checker](https://github.com/CodeDiggs/jobboard/blob/5084a3e75a6cb7eb338ee3599ed8c422129a9f28/docs/site-reliability/check_billing_customers.py), #199 comments 7791782063 and 7791970699.  
DERIVED_FROM: IJB-PROJECT-0103, 0109–0112, IJB-SRE-0171–0172 and IJB-MKT-0121–0122.  
PERFORMED_BY: Successor AI project coordinator. Reliability owns the two backup experiments and checker. Growth and Marketplace own the candidate features.  
ACTION: Add separate history and document verification to the joint recovery assignment. Retain the release order and the original merchant references.  
AUTHORITY: John Giles’s standing billing-first oversight, isolated verification and GitHub coordination instructions. No production or financial action.  
VERIFIED_BY: Read the isolated job and source assertions, checked the combined tree and retirement tree, reviewed both code paths and the Reliability procedure at 5084a3e7.  
EVIDENCE_STATUS: Five browser suites and four synthetic cases passed. Provider responses simulated. No production restoration or new financial observation.  
ADOPTION_STATUS: Coordinator requirement for the recovery rehearsal. Worker acknowledgment of this addition and joint adoption remain unverified. No release claim.  
ORIGIN_CONFIDENCE: Direct evidence for the synthetic distinction. No inference of a live incident, charge, payout or provider behavior.
