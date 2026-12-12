# CI result cache

Result caches use exact keys, with no restore prefix. Only trusted main pushes
save them. Export verification and final shard coverage checks still run; misses
perform complete calculations.

Fingerprint v2 has geometry, export, collision, frontend and environment domains.
The workflow consumes export (CAD cache v4) and collision (shard cache v2).
Geometry and kinematics remain coupled in models/build.py and specs/bmm.json;
both are included in every computational fingerprint. Audit-specific modules
invalidate collision only; viewer template and renderer invalidate frontend only.
Known verification scripts and tests are not production inputs and still execute
under full validation. Unknown tracked inputs and workflow changes invalidate all
computational domains. All domains include installed package versions, Python,
platform, libc and runner image. Missing or symlinked included inputs fail closed.
Old result cache keys are intentionally incompatible. BREP and intersection
caches retain their existing independent namespaces.

Frontend HTML is always rendered separately; it is not a cached export.
No physical sampling, thresholds or pair coverage are changed. The first run
after migration may miss the new result keys. Runtime gains require measurement.
