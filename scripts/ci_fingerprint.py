"""Conservative content fingerprint for trusted main-only CI result caches."""
import hashlib
import pathlib
import platform
import importlib.metadata
import os
import subprocess
import sys

def fingerprint(root):
    root=pathlib.Path(root)
    h=hashlib.sha256()
    # Hash every tracked input except documentation. Conservative invalidation
    # includes tests/workflows and any future model inputs, not just known files.
    # The HTML template is presentation-only; CI always renders it from geometry.json.
    paths=subprocess.check_output(['git','ls-files','-z'],cwd=root).split(b'\0')
    for raw in sorted(filter(None,paths)):
        name=raw.decode('utf-8')
        if name == 'viewer/template.html' or name.startswith('docs/') or name.endswith('.md'):
            continue
        path=root/name
        if not path.is_file():
            raise ValueError(f'missing tracked input {name}')
        h.update(raw+b'\0'+hashlib.sha256(path.read_bytes()).digest())
    # Do not include host kernel release: runners on the same image can differ.
    packages=sorted((d.metadata['Name'].lower(),d.version) for d in importlib.metadata.distributions())
    for value in (sys.version,platform.system(),platform.machine(),
                  str(platform.libc_ver()),os.environ.get('ImageOS',''),
                  os.environ.get('ImageVersion',''),repr(packages)):
        h.update(value.encode()+b'\0')
    return h.hexdigest()

if __name__=='__main__':
    print(fingerprint(pathlib.Path(__file__).resolve().parents[1]))
