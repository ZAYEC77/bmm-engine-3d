"""Opt-in executable cache for a single isolated runner/trust domain."""
import fcntl
import hashlib
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REQUIREMENTS = ("requirements.txt", "requirements-test.txt")


def environment_key(root):
    h = hashlib.sha256()
    values = ("bmm-local-v1", sys.version, str(Path(sys.executable).resolve()),
              platform.platform(), str(platform.libc_ver()))
    for value in values:
        h.update(value.encode() + b"\0")
    for path in [Path(sys.executable).resolve(), Path(__file__).resolve(),
                 *(root / name for name in REQUIREMENTS)]:
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def verify(env):
    python = str(env / "bin/python")
    subprocess.run([python, "-m", "pip", "check"], check=True)
    subprocess.run([python, "-c", "import cadquery, trimesh, numpy, pytest, xdist"],
                   check=True)


def prepare(root, cache):
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = environment_key(root)
    env = cache / key
    marker = env / ".bmm-ready"
    with (cache / (key + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if marker.is_file():
            # Never mutate or remove a published environment while another job
            # may be using it. A failed check requires offline administrator cleanup.
            verify(env)
            return env, "hit"
        if env.exists():
            shutil.rmtree(env)
        # venv scripts embed absolute paths: build in place, publish the marker
        # only after validation. The lock protects incomplete builds.
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
        command = [str(env / "bin/python"), "-m", "pip", "install"]
        for name in REQUIREMENTS:
            command.extend(("-r", str(root / name)))
        subprocess.run(command, check=True)
        verify(env)
        temporary = env / ".bmm-ready.tmp"
        temporary.write_text(key + "\n")
        temporary.replace(marker)
        return env, "miss"


def main():
    root = Path.cwd().resolve()
    cache = Path(os.environ["RUNNER_TOOL_CACHE"]).resolve() / "bmm-local-env"
    env, status = prepare(root, cache)
    with open(os.environ["GITHUB_PATH"], "a") as output:
        print(env / "bin", file=output)
    print(f"Local CAD environment: {status}")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"Local CAD environment: {status}", file=summary)


if __name__ == "__main__":
    main()
