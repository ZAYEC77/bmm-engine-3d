#!/usr/bin/env bash
# Job-private scratch only; persistent caches and output paths stay unchanged.
set -euo pipefail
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
    echo "RAM scratch: $scratch"
    df -h -- "$root"
    ;;
  cleanup)
    marker="$RUNNER_TEMP/bmm-ram-scratch"
    if [[ -f "$marker" ]]; then
      IFS= read -r scratch < "$marker"
      if [[ "$scratch" = /*/bmm-job.* && ! -L "$scratch" && -d "$scratch" ]] &&
         [[ $(findmnt -n -o FSTYPE --target "$scratch") == tmpfs ]]; then
        rm -rf -- "$scratch"
      fi
      rm -f -- "$marker"
    fi
    ;;
  *) exit 2 ;;
esac
