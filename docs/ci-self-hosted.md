# Optional self-hosted CI

Normal CI continues on GitHub-hosted runners by default. Only the tests job
on a push to main can select the dedicated self-hosted runner, and only when
the repository variable BMM_SELF_HOSTED is exactly true. The job then uses
six pytest workers rather than two. Pull requests, manual runs, reference
matrix, collision shards, exports and publication remain hosted.

## Activation

This repository is public. Workflow conditions and runner labels are routing
mechanisms, not security boundaries: untrusted PR workflow code may request
a registered runner. Do not use the existing runner installed on the primary
LLM server directly. Stop and unregister it from this public repository.
Use a dedicated disposable or resettable Ubuntu 24.04 x64 VM with no host
mounts, secrets, Docker socket, privileged credentials, or access to private
networks and services. Restrict outbound network access where practical.
Use an unprivileged service user and a dedicated workspace. Treat the VM as
potentially compromised and rebuild it before trusted use; if that isolation
cannot be maintained, leave this feature disabled and use hosted runners.
A private repository is preferred for sensitive infrastructure.

Register the isolated runner with the custom label bmm-cad-isolated, confirm
the runner is online, and check Python 3.11 setup compatibility. Configure
at least 8 vCPUs and 16 GiB RAM initially. In repository Settings > Secrets
and variables > Actions > Variables set BMM_SELF_HOSTED=true only after
these checks. Do not add this label to the existing bare-metal runner.

To return to hosted runners, remove the variable or set it to false.
An enabled but unavailable runner queues the tests job; GitHub Actions
does not automatically fall back to hosted runners. Cancel that run, disable
the variable, and start a new run (a new main push or manual full validation).
Main publication continues to require a successful CAD build for the exact
main commit; a manual run alone does not replace that push for publication.

No persistent local cache outside the checkout is introduced. Existing
trusted-main Actions cache semantics and collision coverage are unchanged.
The six-worker setting is an initial resource budget, not a measured optimum.
No benchmark is required for activation, but full CI validation is required
before merge and speedup must be measured from real runs.
