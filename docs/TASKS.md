# Initial task register
Status at bootstrap: all below READY or dependency-blocked, no agent running/claimed yet. Create task issues and claim before changes. Use exact paths and current remote SHA in claim. Initial ownership is disjoint.
|ID|Primary|Fallback|Dependencies|Acceptance|
|---|---|---|---|---|
|C01|Claude|Work|none|Audit runtime and storage; publish versioned content/activity/question/receipt contracts and regression harness; baseline tests with actual logs; migration design; no data loss.|
|W01|Work|Claude|none|Audit all objectives/questions/videos; verify manual sources, candidate clips, rights; write source register and content for FL navigation, chords 1–7–6–7, EQ; related challenging questions with every rationale; don't invent playback timestamps.|
|L01|Claude|Work|none|Audit 10 labs; implement first shared studio session/navigation/mixer and actual audio UI path; reuse DSP; negative and alternative solution tests; preserve receipts.|
|C02|Claude|Work|C01|Implement content/assessment adapter and pilot activity sequencing, test fixtures; checkpoint before quota ends.|
|W02|Work|Claude|W01,C01|Author remaining beginner/advanced modules and verified video checkpoint datasets in batches; independent assessment review.|
|L02|Claude|Work|C01,L01|Implement video player/fallback, quiz interactions, progress migration, lesson flow and integration; coordinate contract ownership.|
|P03|Claude|Work|L01,C01|Extend piano roll, synthesis, routing, arrangement, multi-fault PBQs and grading, performance tests.|
|QA01|Work + Claude|Either available agent|pilot PRs|Review three vertical slices, source provenance, actual audio/controls, mobile/Chromebook, accessibility, persistence and remediation.|
|P04|Either released claimant|Other agent|QA01|Expand module by module according to plan, not count-padding; repeat review.|
|R01|Claude coordinator|Work|verified PRs|Integrate on academy/integration, test full traversal, publish evidence and rollback SHA, release autonomously only after all applicable gates pass.|
Every completed task includes tests, PR, remote SHA, journal, defects and next action. Codex is inactive. Work starts W01; Claude starts C01, then L01 and C02/L02 as dependencies permit. Both continuously select independent unclaimed work. If either runs out of usage, the remaining agent uses verified handoffs and continues. No user questions; defer blocked external actions. No idle waiting.
