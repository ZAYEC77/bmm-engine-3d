# Self-hosted CAD RAM scratch

The CAD workflow uses job-private temporary directories on an existing writable
tmpfs mount (default /mnt/bmm-ci-ram, override repository variable BMM_RAM_ROOT).
GitHub-hosted runners and self-hosted runners without that mount keep the default
temporary directory. No mounting or sudo is performed by CI.

Provision a dedicated mount owned by the runner user, with a bounded size
(e.g. 16 GiB), nosuid,nodev and optionally noswap on supported Linux kernels.
All concurrent jobs share that capacity; it is not reserved RAM. TMPDIR, TMP
and TEMP point to a unique directory per CAD job. Persistent virtual environments,
CAD caches, collision databases, exports and artifacts retain their existing
locations and validation semantics.

Cleanup runs even after ordinary failures and cancellation when the runner can
execute the final step. Abrupt shutdown or forced termination can leave scratch
directories: inspect and remove stale bmm-job.* directories only after all jobs
on the host have stopped. Reboot clears tmpfs. Do not mount the whole checkout
or tool cache in tmpfs. A full mount can cause ENOSPC; reduce concurrency or
increase capacity only after measuring available RAM and other workloads.

Compare identical workflow revisions and cache states with and without scratch,
record job step durations, sar disk latency/write volume and memory availability.
A public repository requires genuinely isolated runners; a label or separate
directory does not provide isolation.

Each scratch-enabled job now reports sampled peak allocated scratch bytes, bytes
before cleanup, shared mount peak and sample count in its GitHub Actions summary.
The observer samples approximately once per second; short-lived allocations may
be missed. The shared peak includes other concurrent jobs and is not attributable
to a single job. These measurements do not quantify physical SSD writes saved.
