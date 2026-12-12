"""Optional runner-local snapshots; keys and paths match the remote cache."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile


def valid_key(key):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
        raise ValueError("invalid cache key")
    return key


def paths():
    for line in os.environ["CACHE_PATHS"].splitlines():
        if not line.strip():
            continue
        path = Path(line.strip())
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise ValueError("cache paths must be relative to the workspace")
        yield path


def copy(src, dst):
    if src.is_symlink():
        raise ValueError("symlink in cache path")
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def main():
    key = valid_key(os.environ["CACHE_KEY"])
    mode = os.environ["CACHE_MODE"]
    root = Path.home() / ".cache" / "bmm-engine-3d" / "ci-v1"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    dest = root / key
    requested = list(paths())
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if mode == "restore":
            prefixes = [valid_key(p) for p in os.environ.get("CACHE_PREFIXES", "").splitlines() if p.strip()]
            candidates = [dest] if dest.is_dir() else []
            for prefix in prefixes:
                candidates.extend(sorted(
                    (p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name.startswith(prefix)),
                    key=lambda p: p.stat().st_mtime, reverse=True))
            hit = False
            if candidates:
                source = candidates[0]
                # Verify all requested paths exist before copying any.
                if all((source / p).exists() for p in requested):
                    for p in requested:
                        copy(source / p, p)
                    hit = source == dest
                    print("Local cache restored:", source.name)
            with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                print(f"cache-hit={str(hit).lower()}", file=out)
                print(f"cache-primary-key={key}", file=out)
        elif mode == "save":
            if dest.exists() or not all(p.exists() for p in requested):
                return
            with tempfile.TemporaryDirectory(dir=root, prefix=".stage-") as temp:
                stage = Path(temp) / "snapshot"
                stage.mkdir()
                for p in requested:
                    copy(p, stage / p)
                stage.rename(dest)
            print("Local cache saved:", key)
            # Bound retained snapshots per cache family; locks cover restore/save/prune.
            family = re.sub(r"[0-9a-f]{40,64}", "DIGEST", key)
            siblings = sorted(
                (p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")
                 and re.sub(r"[0-9a-f]{40,64}", "DIGEST", p.name) == family),
                key=lambda p: p.stat().st_mtime, reverse=True)
            for old in siblings[4:]:
                shutil.rmtree(old)
        else:
            raise ValueError("unknown cache mode")


if __name__ == "__main__":
    main()
