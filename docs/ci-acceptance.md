# CI acceptance and reporting

The assemble job remains the required gate. Its routing contract is now a
standalone Python module tested against docs, frontend, full PR, main push
and manual runs, including failures, cancellations, missing and unexpected jobs.
The docs fast path also runs fingerprint and acceptance tests. Exact export and
collision cache status is reported per job/shard; unavailable restores are
distinguished from misses. The assemble summary records route and job results.
These are diagnostic summaries, not a replacement for artifact validation.

## Acceptance before merging the CI stack

Run representative docs-only, template-only and geometry PRs after integrating
the workflow on the base branch. Confirm the expected route, required job
results, artifact availability and full main/manual validation. Compare cold
and warm runs using Actions job timestamps; record individual job durations,
end-to-end elapsed time and cache status, rather than summing parallel jobs.
Use the existing fingerprint invalidation tests and full equivalence audit.
No measured speedup is claimed until actual runs complete. The read-only CAD timing report workflow calculates job span, summed runner time and the longest dependency path (matrix jobs use their maximum duration). It runs after completed CAD builds once merged to main; manual dispatch compares explicit run IDs and attempts. Cache status remains in each CAD job summary; label cold/warm runs explicitly. The dependency path excludes queue delays and is not wall-clock latency. Reports do not gate CAD acceptance.

Integration: #25 retains #24 shared setup and pytest telemetry. Timing tests run on docs-only routes; unstarted cancelled jobs contribute no execution duration.
