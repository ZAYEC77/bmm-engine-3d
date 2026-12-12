# Conditional CI routing

PR-only optimization. Main pushes, manual runs, the published preview branch,
unknown paths, and changes to code, tests, specs or CI always use full validation.
Only README.md and Markdown under docs/ qualify for documentation mode.
Only viewer/template.html (optionally with docs) qualifies for frontend mode:
existing exact-key CAD export and collision caches are reused if available;
cache misses run the original build/audit. Frontend mode retains complete
artifacts and viewer checks, but skips CAD pytest and equivalence jobs.
Documentation mode runs catalog and routing tests, and produces no CAD artifact.
The Pages publisher only consumes main and the designated preview branch,
both of which retain full validation.

The existing assemble check runs even on failed dependencies and rejects any
unexpected skipped, failed or cancelled required job. Full PR validation retains
the shared uncached reference and 49-angle production audit. No change to
fingerprints, physical coverage or collision thresholds.
