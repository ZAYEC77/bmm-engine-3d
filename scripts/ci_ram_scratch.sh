#!/usr/bin/env bash
# Job-private scratch only; persistent caches and output paths stay unchanged.
set -euo pipefail
# Sample allocated bytes (not apparent file size); the mount is shared.
sample() {
  local scratch=$1 stats=$2 bytes used
  bytes=$(du -s -B1 -- "$scratch" 2>/dev/null | awk '{print $1}') || return 0
  used=$(df -B1 --output=used -- "$scratch" 2>/dev/null | tail -n1 | tr -d ' ') || return 0
  [[ "$bytes" =~ ^[0-9]+$ && "$used" =~ ^[0-9]+$ ]] || return 0
  printf '%s %s\n' "$bytes" "$used" >> "$stats"
}
case "${1:-}" in
  setup)
    root=${BMM_RAM_ROOT:-/mnt/bmm-ci-ram}
    if [[ ! -d "$root" || ! -w "$root" ]] ||
       ! mountpoint -q -- "$root" ||
       [[ $(findmnt -n -o FSTYPE --mountpoint "$root") != tmpfs ]]; then
      echo "::notice::RAM scratch unavailable; using default temporary directory"
      exit 0
    fi
    root=$(realpath -- "$root")
    scratch=$(mktemp -d "$root/bmm-job.XXXXXXXXXX")
    # Keep cleanup pointer in runner-owned temporary directory, not the checkout.
    marker="$RUNNER_TEMP/bmm-ram-scratch"
    printf '%s\n' "$scratch" > "$marker"
    printf 'TMPDIR=%s\nTMP=%s\nTEMP=%s\n' "$scratch" "$scratch" "$scratch" >> "$GITHUB_ENV"
    stats="$RUNNER_TEMP/bmm-ram-scratch.stats"
    : > "$stats"
    sample "$scratch" "$stats"
    # Detached observer: no inherited CI log pipes; stop marker is unique to this job.
    # Preserve GitHub's process tracking so the runner can reap it on cancellation.
    nohup bash "$0" monitor "$scratch" "$stats" </dev/null >/dev/null 2>&1 &
    echo "RAM scratch: $scratch"
    df -h -- "$root"
    ;;
  monitor)
    scratch=$2
    stats=$3
    while [[ -d "$scratch" && -f "$stats" && ! -e "$stats.stop" ]]; do
      sample "$scratch" "$stats"
      sleep 1
    done
    ;;
  cleanup)
    marker="$RUNNER_TEMP/bmm-ram-scratch"
    if [[ -f "$marker" ]]; then
      IFS= read -r scratch < "$marker"
      if [[ "$scratch" = /*/bmm-job.* && ! -L "$scratch" && -d "$scratch" ]] &&
         [[ $(findmnt -n -o FSTYPE --target "$scratch") == tmpfs ]]; then
        stats="$RUNNER_TEMP/bmm-ram-scratch.stats"
        touch "$stats.stop"
        sample "$scratch" "$stats"
        final=$(du -s -B1 -- "$scratch" | awk '{print $1}')
        peak=$(awk '$1>m {m=$1} END {print m+0}' "$stats")
        mount_peak=$(awk '$2>m {m=$2} END {print m+0}' "$stats")
        samples=$(wc -l < "$stats")
        {
          printf '## RAM scratch performance\n\n'
          printf '| Metric | Bytes |\n|---|---:|\n'
          printf '| Job scratch peak (sampled) | %s |\n' "$peak"
          printf '| Job scratch before cleanup | %s |\n' "$final"
          printf '| Shared tmpfs peak (all jobs) | %s |\n' "$mount_peak"
          printf '\nSamples: %s (approximately 1 second interval).\n' "$samples"
        } | tee -a "$GITHUB_STEP_SUMMARY"
        rm -rf -- "$scratch"
        rm -f -- "$stats" "$stats.stop"
      fi
      rm -f -- "$marker"
    else
      printf '## RAM scratch performance\n\nNot enabled (or setup did not complete).\n' >> "$GITHUB_STEP_SUMMARY"
    fi
    ;;
  *) exit 2 ;;
esac
