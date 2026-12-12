"""Fail-closed routing; main always produces complete publishable artifacts."""
import os
import subprocess
from pathlib import PurePosixPath

INFRASTRUCTURE = frozenset({
    '.github/workflows/build.yml',
    '.github/workflows/ci-timing.yml',
    '.github/workflows/pages-preview.yml',
    '.github/actions/setup-cad/action.yml',
    '.github/actions/restore-cad-bodies/action.yml',
    'scripts/ci_changes.py', 'scripts/ci_acceptance.py',
    'scripts/ci_fingerprint.py', 'scripts/ci_local_env.py', 'scripts/ci_timing.py',
    'tests/test_ci_changes.py', 'tests/test_ci_acceptance.py',
    'tests/test_ci_fingerprint.py', 'tests/test_ci_local_env.py', 'tests/test_ci_timing.py',
})


def classify(paths, event='pull_request', head_ref=''):
    if event not in {'pull_request', 'push'} or head_ref == 'feat/viewer-drawer':
        return 'full'
    paths = set(paths)
    if not paths:
        return 'full'

    def docs(path):
        p = PurePosixPath(path)
        return path == 'README.md' or (
            path.startswith('docs/') and p.suffix == '.md'
        )

    if all(docs(p) for p in paths):
        return 'docs' if event == 'pull_request' else 'ci-only'
    if all(docs(p) or p == 'viewer/template.html' for p in paths):
        return 'frontend'
    if all(docs(p) or p in INFRASTRUCTURE for p in paths):
        return 'ci-only'
    return 'full'


def main():
    mode = 'full'
    event = os.environ.get('EVENT', '')
    base = os.environ.get('BASE', '')
    if event in {'pull_request', 'push'} and base and base != '0' * 40:
        try:
            raw = subprocess.check_output([
                'git', 'diff', '--name-only', '-z', '--no-renames', base, 'HEAD', '--'
            ])
            paths = [p.decode('utf-8') for p in raw.split(b'\0') if p]
            mode = classify(paths, event, os.environ.get('HEAD_REF', ''))
        except (subprocess.CalledProcessError, UnicodeError, OSError):
            print('Unable to classify changes; using full validation')
    print(f'CI mode: {mode}')
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'mode={mode}', file=output)


if __name__ == '__main__':
    main()
