# CI routing and exact result cache

Main push compares the event's before SHA to HEAD. Manual, unknown, empty,
or unclassifiable changes remain full. Main docs and known CI-only changes
run CI regression tests and produce complete publishable artifacts; viewer
changes reuse verified computational outputs where possible. PR docs retain
the lightweight documentation route. The dedicated preview remains full.

Fingerprint v3 hashes the installed environment, tracked computational inputs,
and the relevant build workflow job's actual commands, flags, matrix and
environment. Unrelated workflow jobs, runner routing and the known local
environment selector do not invalidate computational results. Unknown inputs
are still included. Cache misses still execute the normal build and collision
audit. This version change intentionally causes a one-time exact cache miss.
No collision thresholds, angular coverage or CAD geometry are changed.
