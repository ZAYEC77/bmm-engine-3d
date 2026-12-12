# Parallel independent reference

The previous reference job took 1741 seconds in run 48708589686. The new
matrix executes static and all five original sampled angles independently
on hosted runners, each with the original serial reference scan and no
BREP, intersection or cross-angle reuse. It does not use the optimized
shard scheduler or merger; the independent aggregator requires the exact
six reports, consistent component counts and valid hits. Ties retain the
earliest angle as in the original serial audit.

The existing serial reference CLI remains unchanged for independent checks.
The 49-angle production audit and all three candidate comparisons remain
mandatory in full PR validation. Actual wall time depends on runner
availability and the slowest sample. No self-hosted execution is enabled
by this change; isolate the registered runner before routing trusted jobs.
