# Incremental collision audit

Optional BMM_COLLISION_CACHE points to a SQLite database. Keys use ordered exact BREP byte digests, absolute transforms, CAD/Python versions and audit implementation hashes. AABB pruning and intra-run pose reuse remain unchanged. Only actual boolean computations populate the persistent cache; zero volumes are cached too. Workers use separate SQLite connections with transactions and busy timeout. Cache snapshots are per shard and only main pushes publish them. --no-reuse bypasses both reuse layers, --reference stays serial. BREP serialization may vary across kernel builds or topology order, causing safe misses. PR CI now checks cold and warm cache against a serial reference over four angles, asserts no new cache keys on the warm run, and exercises a real nonzero intersection with a changed pose. Full 48-angle warm equivalence remains pending. PR #11 is merged.

Cold and warm geometry cache consumers both import the saved BREP before applying placements; this avoids serialization differences between freshly constructed and restored solids. The persistent intersection namespace also includes the geometry cache implementation. The cold/warm row-count assertion remains strict.

Parallel scans now export the freshly prepared, ordered assembly to a private
per-audit BREP snapshot before the static boolean scan. Spawned workers import
independent copies of that snapshot rather than reconstructing the same geometry
independently in each interpreter; their cache identities hash those exact
input bytes, not a further independent re-export. The serial reference still builds and scans
without this snapshot. No persistent geometry key, collision threshold or pair
coverage is relaxed. Cold and warm audits each build their own snapshot; the
strict no-new-rows check remains. Unexpected warm misses print up to 25 physical
pair names, exact BREP digests, poses and keys per process for diagnosis.
