# Collision audit performance

Baseline run 47749817717: 271 seconds for 48 samples at 15 degrees, 92 components. Optimize by computing each placed solid bounding box once per sample and running independent samples in two spawned processes. Keep original candidate enumeration, exact boolean intersection, volume threshold, sample angles, and aggregation ordering. No pair exclusions, geometry changes or coarser sampling. Two workers is a conservative starting point, not a measured optimum.

Run the original serial algorithm with --reference; compare reports and time using python -m scripts.benchmark_collision --step 15 --workers 2. PR CI compares four positions (180-degree stride) in addition to the normal 48-position optimized audit. Full equivalence can be checked manually using the 15-degree benchmark. The benchmark adds work to PR CI but not main deployments. No guaranteed speedup until measured. Strict mode remains opt-in because known model collisions are still being resolved.
