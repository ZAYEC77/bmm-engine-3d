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
No measured speedup is claimed until actual runs complete. Automatic critical
path calculation is deferred; GitHub Actions job timestamps remain the source.
