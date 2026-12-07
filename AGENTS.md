# Agent instructions — BMM reconstruction

Every automated or manual agent run must read this file from the current main HEAD before planning or editing. Treat this roadmap as the repository's current functional priority, not as permission to bypass the owner's validation rules.

## P0 — functional development
1. [Implemented] v0.9-dev.3: moving PD rocker linkage, four rockers, four rollers, common pivot axis, mechanically coupled plungers; 92 → 97 components; synchronize CAD, STEP, GLB, viewer, tests and full 720° collision audit.
2. [Implemented] v0.9-dev.4: helical valve springs and dynamic compression.
3. [Completed; release CI #42 success] v0.9: see docs/validation-v0.9.md.
4. [Completed; release CI #53 success at 3dc84c06; deployed report externally verified] v0.10 timing belt drive: 103 components, 104 belt teeth, 49 sampled angles, zero colliding pairs, CI #52 success. See [docs/validation-v0.10.md](docs/validation-v0.10.md) and [docs/timing-drive-spec.md](docs/timing-drive-spec.md).
5. [Completed; release CI #63 success at 60846810; deployed report externally verified] v0.11 lubrication system: 119 mechanical components, 172 tests passed, 49 sampled angles, zero colliding pairs, CI #62 success, deployed report externally verified. See [docs/validation-v0.11.md](docs/validation-v0.11.md) and [docs/lubrication-spec.md](docs/lubrication-spec.md).
6. [Completed; release CI #73 success at 91e4f36e; owner accepted release] v0.12: 139 components, 256 tests, 49 angles, zero pairs. See docs/validation-v0.12.md.
7. **Next P0: v0.13 accessories.** Owner explicitly lifted hold after release verification. See [docs/accessories-spec.md](docs/accessories-spec.md). Specification validated at d5033c62 (CI #74 success, 49 angles, zero pairs); dev.1 validated at 8e4da8d1 (CI #75 success, 142/0/49, owner local 263 tests +199 subtests); dev.2 six accessory bodies implemented pending CI and audit. Target 163 mechanical components; increments 142, 148, 151, 155, 160, 163. Preserve baseline geometry and full audit; revise estimated packaging only with documented evidence and tests. Continue v0.14 exploded view and v1.0 final validation after v0.13 release validation.

## Mandatory run completion criteria
- If the current HEAD has green CI and a clean required collision audit, implement the next functional change and create a commit on main during this run. Analysis alone is not a deliverable.
- If the stage is too large, implement and commit a coherent, testable functional increment rather than ending with a plan. For v0.13, validate dev.2 CI and clean audit before dev.3.
- End a development run without a commit only for a concrete technical blocker (including required CI still pending beyond the retry policy below, unresolved validation failure that cannot be fixed in the run, access failure, or an unrecoverable concurrent HEAD change). Record the precise cause, failing command/API or check, exact error or status, and what remains undone. Do not claim implementation or a future commit as completed. If HEAD changes, attempt a safe retry against the new validated HEAD before declaring a blocker.
- Report the actual commit SHA and CI status. Once v1.0 is validated, follow the automation stop rule rather than creating unnecessary commits.

## Infrastructure freeze
No discretionary CI, cache, benchmark or performance PRs before v1.0. Change infrastructure only to resolve a concrete blocker preventing functional development or trustworthy validation. Preserve consolidated collisions.json, existing cache correctness and full pair coverage.

## Validation and concurrency
Inspect current main SHA and its CI, consolidated collision report and Pages deployment. If CI is running, do not advance the dependent stage yet. Treat in_progress as a transient state, not an immediate blocker. Recheck CI for the exact current HEAD after 2–3 minutes, up to four retries within the available run budget. Recheck HEAD on each attempt. A red CI is a validation blocker; a pending CI becomes a timeout blocker only after the required workflow has been unfinished for more than 15 minutes. If the run budget or execution capabilities prevent completing the retry policy, report that concrete limitation and the last observed CI status explicitly; never label pending CI green or bypass validation. As soon as CI is green and the required collision audit is clean, implement and commit the next functional increment in the same run. If failures or collisions exist, fix them before advancing. Never lower thresholds or exclude pairs to hide collisions. Direct commits to main are authorized; use expected_sha. If HEAD changes, reread this file and relevant source at the new HEAD, preserve other changes and retry after validation. Do not replace unrelated infrastructure files. Prefer one functional increment at a time.

Mark estimated dimensions explicitly; BMM-specific sources take priority, BMP screenshots are qualitative references only. Report actual commits, CI results, limitations and blockers in Ukrainian. A sampled collision audit is not proof of continuous clearance or OEM accuracy.
