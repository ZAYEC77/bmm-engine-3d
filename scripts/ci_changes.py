"""Conservative PR-only routing; all main builds retain complete artifacts."""
import os
import subprocess
from pathlib import PurePosixPath


def classify(paths, event='pull_request', head_ref=''):
    # The publisher currently expects complete artifacts for this preview.
    if event != 'pull_request' or head_ref == 'feat/viewer-drawer':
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
        return 'docs'
    if all(docs(p) or p == 'viewer/template.html' for p in paths):
        return 'frontend'
    return 'full'


def main():
    mode = 'full'
    event = os.environ.get('EVENT', '')
    base = os.environ.get('BASE', '')
    if event == 'pull_request' and base:
        try:
            # Checkout is the PR merge commit. Compare its actual tree to base.
            # Disable rename detection so both old and new paths are classified.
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
