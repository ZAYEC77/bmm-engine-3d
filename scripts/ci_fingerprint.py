"""Conservative content fingerprint for trusted main-only CI result caches."""
import hashlib
import pathlib
import platform
import subprocess
import sys

def fingerprint(root):
    root=pathlib.Path(root)
    h=hashlib.sha256()
    # Hash every tracked input except documentation. Conservative invalidation
    # includes tests/workflows and any future model inputs, not just known files.
    paths=subprocess.check_output(['git','ls-files','-z'],cwd=root).split(b'\0')
    for raw in sorted(filter(None,paths)):
        name=raw.decode('utf-8')
        if name.startswith('docs/') or name.endswith('.md'):
            continue
        path=root/name
        if not path.is_file():
            raise ValueError(f'missing tracked input {name}')
        h.update(raw+b'\0'+hashlib.sha256(path.read_bytes()).digest())
    for value in (sys.version,platform.platform(),platform.machine(),
                  subprocess.check_output([sys.executable,'-m','pip','freeze','--all']).decode()):
        h.update(value.encode()+b'\0')
    return h.hexdigest()

if __name__=='__main__':
    print(fingerprint(pathlib.Path(__file__).resolve().parents[1]))
