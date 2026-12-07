# Agent instructions — BMM reconstruction

Every automated or manual agent run must read this file from the current main HEAD before planning or editing. Treat this roadmap as the repository's current functional priority, not as permission to bypass the owner's validation rules.

## P0 — functional development
1. [Implemented] v0.9-dev.3: moving PD rocker linkage, four rockers, four rollers, common pivot axis, mechanically coupled plungers; 92 → 97 components; synchronize CAD, STEP, GLB, viewer, tests and full 720° collision audit.
2. [Implemented] v0.9-dev.4: helical valve springs and dynamic compression.
3. [Validated at 1a9d83ee; release label pending CI] v0.9: see docs/validation-v0.9.md.
4. **Next P0 after release CI:** v0.10: timing belt drive.
5. Continue v0.11 lubrication, v0.12 turbo/manifolds, v0.13 accessories, v0.14 exploded view, v1.0 final validation.

## Infrastructure freeze
No discretionary CI, cache, benchmark or performance PRs before v1.0. Change infrastructure only to resolve a concrete blocker preventing functional development or trustworthy validation. Preserve consolidated collisions.json, existing cache correctness and full pair coverage.

## Validation and concurrency
Inspect current main SHA and its CI, consolidated collision report and Pages deployment. If CI is running, do not advance the dependent stage. If failures or collisions exist, fix them before advancing. Never lower thresholds or exclude pairs to hide collisions. Direct commits to main are authorized; use expected_sha. If HEAD changes, reread this file and relevant source at the new HEAD, preserve other changes and retry after validation. Do not replace unrelated infrastructure files. Prefer one functional increment at a time.

Mark estimated dimensions explicitly; BMM-specific sources take priority, BMP screenshots are qualitative references only. Report actual commits, CI results, limitations and blockers in Ukrainian. A sampled collision audit is not proof of continuous clearance or OEM accuracy.
