# Local CAD Python environment

CI #208 incremental-equivalence restored a 449 MB remote pip cache in about
166 seconds, missed the workspace venv cache, and then installed dependencies.
Self-hosted setup now skips remote pip/venv restore and uses local pip storage.
Hosted setup is unchanged.

Optional BMM_LOCAL_ENV=true enables a runner-local venv in
RUNNER_TOOL_CACHE/bmm-local-env, keyed by interpreter, platform, requirements
and implementation. Each runner must have its own tool cache. A file lock
protects creation; a completion marker publishes only verified environments.
Published environments are not modified or removed automatically. Stop the
runner before removing a corrupt or obsolete environment. Transitive
dependencies are not fully locked; installed-package fingerprints remain in
use. This is not a reproducible dependency lock.

Security: this is an executable cache, NOT a trust boundary. Enable only on
isolated runners serving a single trusted code domain. Never reuse it between
untrusted PRs and trusted builds. A public repository's self-hosted labels and
workflow conditions cannot guarantee this isolation. Keep the variable unset
unless the administrator has enforced isolation outside the workflow.
Even with the variable unset, local pip storage requires the same isolation
and reset policy already documented in ci-self-hosted.md. No host mounts or
private network access. Hosted runners remain the safer public PR default.

Measure cold/warm setup duration and verify imports, full CAD tests, collision
and equivalence reports before merging. BREP/intersection cache changes are
outside this PR.

The caller passes BMM_LOCAL_ENV explicitly as the local-env composite input.
Cache hit/miss is printed in both the job log and summary.
