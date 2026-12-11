"""Compare independent candidate reports with one uncached serial reference."""
import argparse
import json
from pathlib import Path
from scripts.benchmark_collision import compare


def verify(directory):
    directory=Path(directory)
    reference=json.loads((directory/'reference.json').read_text())
    for name in ('sharded','cold','warm'):
        candidate=json.loads((directory/f'{name}.json').read_text())
        compare(reference,candidate)
        print(f'{name}: matches serial reference',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    verify(parser.parse_args().directory)


if __name__=='__main__':
    main()
