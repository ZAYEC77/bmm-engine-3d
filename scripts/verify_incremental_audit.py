"""Measure cold/warm persistent cache and compare against exact reference."""
import argparse
import json
import os
import sqlite3
import tempfile
import time
from pathlib import Path
from scripts.benchmark_collision import compare
from models.collision_audit import audit

def rows(path):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT count(*) FROM volumes').fetchone()[0]

def candidate():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'volumes.sqlite'
        os.environ.pop('BMM_CAD_CACHE',None)
        os.environ.pop('BMM_COLLISION_CACHE',None)
        os.environ['BMM_CAD_CACHE']=str(Path(d)/'brep')
        os.environ['BMM_COLLISION_CACHE']=str(path)
        t=time.perf_counter()
        cold=audit(180,workers=2)
        cold_time=time.perf_counter()-t
        cold_rows=rows(path)
        assert cold_rows>0
        t=time.perf_counter()
        warm=audit(180,workers=2)
        warm_time=time.perf_counter()-t
        warm_rows=rows(path)
        assert warm_rows==cold_rows,(cold_rows,warm_rows)
        print(f'Incremental cache checks passed: {cold_rows} persistent keys; '
              f'cold={cold_time:.2f}s warm={warm_time:.2f}s speedup={cold_time/warm_time:.2f}x')
        return cold,warm

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-output',type=Path)
    args=parser.parse_args()
    if args.candidate_output:
        cold,warm=candidate()
        args.candidate_output.mkdir(parents=True,exist_ok=True)
        for name,report in [('cold',cold),('warm',warm)]:
            (args.candidate_output/f'{name}.json').write_text(json.dumps(report,indent=2)+'\n')
        return
    os.environ.pop('BMM_CAD_CACHE',None)
    os.environ.pop('BMM_COLLISION_CACHE',None)
    baseline=audit(180,workers=1,reference=True,reuse=False)
    cold,warm=candidate()
    compare(baseline,cold)
    compare(baseline,warm)
    print('Incremental cache equivalence passed')

if __name__=='__main__':
    main()
