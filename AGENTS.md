# Agent instructions — BMM reconstruction

Every automated or manual agent run must read this file from the current main HEAD before planning or editing. Treat this roadmap as the repository's current functional priority, not as permission to bypass the owner's validation rules.

## P0 — functional development
1. [Implemented] v0.9-dev.3: moving PD rocker linkage, four rockers, four rollers, common pivot axis, mechanically coupled plungers; 92 → 97 components; synchronize CAD, STEP, GLB, viewer, tests and full 720° collision audit.
2. [Implemented] v0.9-dev.4: helical valve springs and dynamic compression.
3. [Completed; release CI #42 success] v0.9: see docs/validation-v0.9.md.
4. **Next P0: v0.10 timing belt drive.** Read and implement [docs/timing-drive-spec.md](docs/timing-drive-spec.md) before making changes. Follow its staged acceptance gates, then proceed to v0.11 only after successful release CI and clean consolidated audit.
5. Continue v0.11 lubrication, v0.12 turbo/manifolds, v0.13 accessories, v0.14 exploded view, v1.0 final validation.

## Mandatory run completion criteria
- If the current HEAD has green CI and a clean required collision audit, implement the next functional change and create a commit on main during this run. Analysis alone is not a deliverable.
- If the stage is too large, implement and commit a coherent, testable functional increment rather than ending with a plan. For the current stage, prioritize v0.10-dev.1: 22T crank and 44T cam sprockets, tensioner, idler, water pump, closed YZ belt path and mounting interfaces, targeting 103 components; tooth phasing and moving belt teeth belong to dev.2. Follow docs/timing-drive-spec.md.
- End a development run without a commit only for a concrete technical blocker (including pending required CI, unresolved validation failure that cannot be fixed in the run, access failure, or an unrecoverable concurrent HEAD change). Record the precise cause, failing command/API or check, exact error or status, and what remains undone. Do not claim implementation or a future commit as completed. If HEAD changes, attempt a safe retry against the new validated HEAD before declaring a blocker.
- Report the actual commit SHA and CI status. Once v1.0 is validated, follow the automation stop rule rather than creating unnecessary commits.

## Infrastructure freeze
No discretionary CI, cache, benchmark or performance PRs before v1.0. Change infrastructure only to resolve a concrete blocker preventing functional development or trustworthy validation. Preserve consolidated collisions.json, existing cache correctness and full pair coverage.

## Validation and concurrency
Inspect current main SHA and its CI, consolidated collision report and Pages deployment. If CI is running, do not advance the dependent stage. If failures or collisions exist, fix them before advancing. Never lower thresholds or exclude pairs to hide collisions. Direct commits to main are authorized; use expected_sha. If HEAD changes, reread this file and relevant source at the new HEAD, preserve other changes and retry after validation. Do not replace unrelated infrastructure files. Prefer one functional increment at a time.

Mark estimated dimensions explicitly; BMM-specific sources take priority, BMP screenshots are qualitative references only. Report actual commits, CI results, limitations and blockers in Ukrainian. A sampled collision audit is not proof of continuous clearance or OEM accuracy.
