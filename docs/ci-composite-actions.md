# Shared CI actions

The CAD build workflow uses two repository-local composite actions:

- setup-cad: Python 3.11, pip cache, runner/runtime-specific virtualenv
  key, restore, pip check and import validation, rebuild on failure,
  PATH update and save on main pushes only.
- restore-cad-bodies: existing BREP cache restore and output forwarding.
  The build job still saves bodies only after export verification.

Checkout remains a caller responsibility. Reference and equivalence jobs
do not restore the BREP or intersection caches; their independent checks
remain intact. Artifact transfer, result keys, collision shard parameters,
job routing and validation gates are unchanged. The benchmark workflow
intentionally retains its separate requirements-only setup; frontend,
documentation, assemble and Pages do not install the CAD stack.

The composite actions require the same hosted Linux environment as the
existing CAD jobs. Cache key formats are unchanged; the new action source
is included in the conservative production fingerprints.
