# Optional self-hosted CAD CI

Set repository variable BMM_SELF_HOSTED=true to route every job in CAD build
to Linux x64 runners labelled bmm-cad-isolated, for main pushes, manual
runs and same-repository PRs. Fork PRs use GitHub-hosted runners. With the
variable unset or false, all jobs use ubuntu-24.04. The privileged Pages
publisher and optional benchmark workflow remain GitHub-hosted.

The self-hosted pytest job uses six workers, hosted pytest uses two.
Collision still uses four shards with two workers each. The six independent
uncached reference samples remain separate jobs. All existing coverage,
comparison gates, output verification and artifact publication are retained.
New pushes cancel obsolete runs on the same workflow/ref.

## Runner pool

Start with four independent runner registrations on isolated Ubuntu 24.04
x64 VMs, with separate runner directories, workspaces and tool caches.
Each runner handles one job at a time. Six registrations may reduce matrix
queueing further, subject to memory and CPU contention. For a shared
24-thread/64 GiB host, budget CPU/RAM across all VMs and other services;
do not assign six pytest processes to every runner simultaneously.
Install git, curl, ca-certificates, python3 and time. Verify actions/setup-python
can provision Python 3.11 and actions/setup-node can provision Node 22.
Ensure each service user can write its own workspace and tool cache.

## Security and activation

This repository is public. Workflow conditions and runner labels are routing
mechanisms, not security boundaries: untrusted PR workflow code may request
a registered runner. Do not register a runner directly on the primary LLM
server. Stop and unregister any such runner. Use disposable/resettable VMs
with no host mounts, secrets, Docker socket, privileged credentials or
private network access. Treat them as potentially compromised and rebuild
before trusted use. If this isolation cannot be maintained, use hosted
runners and a private repository for sensitive infrastructure.

Register each isolated runner with bmm-cad-isolated, verify online status,
then set BMM_SELF_HOSTED=true in Settings > Secrets and variables > Actions
> Variables. Disable the variable and launch a fresh run to return to
hosted runners; unavailable self-hosted runners do not automatically fall
back. Publication requires a successful main push build for the exact HEAD.

No persistent cache outside checkout is introduced. Existing trusted-main
Actions cache semantics remain unchanged. Benchmark and measured resource
tuning are deferred.
