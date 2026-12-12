# Pytest critical-path optimization

Baseline: run 48708589686, tests job 149725920284, 422 tests in 427.70s.
Slowest calls: turbo swept clearance 85.53s, gallery continuity 25.55s,
accessory unit clearance/BOM 22.68s, PD roller clearance 19.22s, geometry
cache cold/warm 17.33s, pump gear clearance 11.34s. Valve cover sampled
clearance repeatedly prepared the assembly (about 5s per test).

Split long loops into individually schedulable cases, retaining 49 turbo
engine angles (0..720 step 15), 72 rotor phases (0..355 step 5),
24 PD angles (0..690 step 30), all six accessory phases and 31 pump phases.
Retain every original assertion, pair and tolerance. Module fixtures reuse
read-only shape generators per worker; no cache test or production model
changes. CAD operations still use exact overlap. Keep two xdist workers
and load scheduling until measurements justify a worker-count change.
JUnit XML and /usr/bin/time -v provide per-test and resource telemetry.

Expected benefit is less repeated shape preparation and better work
distribution, not a measured speedup yet. Validate full suite before merge.
