# Technical contracts v1 (C01) — owner: Claude. Education-side content contracts live in docs/contracts/education/ (owner: Work).

Status: v1 DRAFT, backward-compatible with release 4 / schema 3. Machine-readable schemas: `app/contracts/*.schema.json`. Executable checks: `node tests/run.js`.

## 0. Audited baseline (measured from source at b73df2a, enforced by tests)
72 lessons / 16 modules / 242 three-option lesson checks (correct stored as `correct`, shuffled at runtime) / 33 `examQuestions`. **Legacy lesson IDs are not positional**: gating uses array order (`sequence` 1..72); IDs 49–53, 54–59, 60–63, 64–66, 67–70, 71 were inserted into earlier positions. Any reorder must keep `id`, add a `sequence`, and never key progress by position.
Storage keys: `producer-academy-v4` (+`-recovery`; v1–v3 fallbacks read), `producer-academy-v3-lab-receipts` (shared by labs tab ↔ reader via `storage` event), `producer-academy-reader-bookmarks-v1`, `producer-academy-reader-tabs-v1`. Legacy audit findings: index.html has the live progress code (`validate`, `save`); progression.js is gate policy; labs/engine.js is Node-exportable (tested); duplicated lesson data exists inline in index.html (349 KB) and curriculum.json (345 KB).

## 1. Storage contract (`app/contracts/storage.js`)
`migrate(oldState,{lessonIds})` → additive state: keeps every legacy field, keeps orphan lesson ids (flagged), stamps each legacy history entry `contentVersion:"legacy-v6"` so revised answer keys are never applied to old attempts, adds `activities`, `video`, `review` maps and `contract:{version:1}`, `legacy:{sourceSchema,sourceRelease}`. Idempotent. Corrupt input returns `{ok:false,raw}` so the caller must keep the raw string (write to `-recovery`) before any overwrite. `mergeReceipts` = union by `at`, cap 20 (matches lab.js/progression.js).
Rules: no destructive writes before a recovery copy; export/import is JSON of the whole state; quota failure surfaces a visible status; progress is per-browser (not an account).

## 2. Content manifest (per module file, lazy-loaded; schema `content-module.schema.json`)
`{contractVersion,moduleId,legacyModule,lessons:[{id,legacyId?,version,sequence,prereq:[ids],objectives:[{id,text}],activities:[Activity]}]}`. Activity kinds: `read`, `worked-example`, `video`, `check`, `lab`, `pbq`, `reflection`. Every activity has `id`, `version`, `objectives:[ids]`, and `required:boolean`. Stable IDs are immutable; content change bumps `version`.

## 3. Question item (`question.schema.json`)
`id, version, objective, difficulty(1-3), cognitive(recall|apply|analyze|synthesize), type(single|multi|numeric|order|match|hotspot|pbq-ref), stem, options:[{id,text,rationale}] (≥3 when natural, 4 preferred; every option has a rationale), answer (ids or numeric+tolerance), accessibilityAlt, provenance:{author,reviewedBy,status(draft|reviewed|approved)}, retryGroup`. Options are shuffled with a seeded PRNG from the attempt seed, never by content. Items whose `provenance.status!=="approved"` are not gradable toward gates.

## 4. Video checkpoint (`video.schema.json`)
`{id,provider,videoId,publisher,objective,start,end,verified:{by,at,method}|null,checkpoints:[{at,itemId}],fallback:{kind,activityId}}`. **A clip with `verified:null` is rendered as a text fallback and cannot gate progress** (no guessed timestamps). State saved: `{position,watched,answered:{itemId:bool},skipped}` — skipped ≠ watched ≠ answered ≠ mastered.

## 5. Lab receipt (existing, frozen, `receipt.schema.json`)
`{schema:1,id,at,passed,score,total,checks:[{name,ok}],metrics,baseline,state,reason}`. A receipt counts only if `schema===1 && id matches && passed && checks.length===LAB_COUNTS[id] && every ok`. New labs: add to `LAB_COUNTS` and `REQUIRED_LABS`; a receipt may add optional `technique:{...}` (outcome + technique grading) without changing the above. New receipt schemas get a new `schema` number and the old reader must ignore them.

## 6. Gate policy (frozen; tested)
Lesson mastered = 100% of lesson checks ∧ practice flag ∧ note ≥20 chars ∧ required lab receipt(s). Next lesson requires all earlier lessons (array order) mastered and all earlier modules' exams passed at ≥85% with `passed:true`. Failed exam → remediation list; re-pass those lesson checks before retake.

## 7. Compatibility rules
Additive only; unknown fields preserved; no change to LAB_COUNTS semantics without migration entry; release candidates build on branches and are verified with `node tests/run.js` before merge to `academy/integration`.
