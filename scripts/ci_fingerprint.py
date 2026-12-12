"""Versioned, conservative fingerprints for trusted main-only result caches.

Geometry and kinematics currently share models/build.py and specs/bmm.json.
Do not pretend those inputs can be independently invalidated until separated.
Unknown tracked inputs invalidate both computational domains.
"""
import argparse
import hashlib
import importlib.metadata
import os
import pathlib
import platform
import subprocess
import sys

DOMAINS = ('geometry', 'export', 'collision', 'frontend', 'environment')
# Exact known non-runtime files, rather than excluding arbitrary Python files.
PRESENTATION = {'viewer/template.html', 'scripts/render_viewer.py'}
AUDIT_ONLY = {
    'models/audit_schedule.py', 'models/collision_audit.py',
    'models/intersection_cache.py', 'scripts/merge_collision_reports.py',
}
VALIDATION_ONLY = {
    'scripts/verify_exports.py', 'scripts/verify_audit_reports.py',
    'scripts/verify_incremental_audit.py', 'scripts/verify_sharded_audit.py',
    'scripts/benchmark_collision.py', 'scripts/ci_changes.py',
}


def environment_values():
    packages = sorted((d.metadata['Name'].lower(), d.version)
                      for d in importlib.metadata.distributions())
    return (sys.version, platform.system(), platform.machine(),
            str(platform.libc_ver()), os.environ.get('ImageOS', ''),
            os.environ.get('ImageVersion', ''), repr(packages))


def include(name, domain):
    if domain == 'environment':
        return name in {'requirements.txt', 'requirements-test.txt'}
    if name in {'README.md', 'AGENTS.md', '.gitignore'} or (
        name.startswith('docs/') and name.endswith('.md')
    ):
        return False
    if name.startswith('tests/') or name in VALIDATION_ONLY:
        return False
    # Workflow changes can alter commands or flags; retain conservative
    # invalidation until execution parameters are separately declared.
    if name in PRESENTATION:
        return domain == 'frontend'
    if name in AUDIT_ONLY:
        return domain == 'collision'
    return True


def fingerprint(root, domain='export'):
    if domain not in DOMAINS:
        raise ValueError(f'unknown fingerprint domain: {domain}')
    root = pathlib.Path(root)
    h = hashlib.sha256()
    h.update(f'bmm-fingerprint-v2:{domain}\0'.encode())
    paths = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).split(b'\0')
    for raw in sorted(set(filter(None, paths))):
        name = raw.decode('utf-8')
        if not include(name, domain):
            continue
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f'missing or unsupported tracked input {name}')
        h.update(raw + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    for value in environment_values():
        h.update(value.encode() + b'\0')
    return h.hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--domain', choices=DOMAINS, default='export')
    args = parser.parse_args()
    print(fingerprint(pathlib.Path(__file__).resolve().parents[1], args.domain))
