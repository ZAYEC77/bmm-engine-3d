"""Measure cold/warm persistent cache and compare against exact reference."""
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

def main():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'volumes.sqlite'
        os.environ.pop('BMM_CAD_CACHE',None)
        os.environ.pop('BMM_COLLISION_CACHE',None)
        baseline=audit(180,workers=1,reference=True)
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
        compare(baseline,cold)
        compare(baseline,warm)
        assert warm_rows==cold_rows,(cold_rows,warm_rows)
        print(f'Incremental cache equivalence passed: {cold_rows} persistent keys; '
              f'cold={cold_time:.2f}s warm={warm_time:.2f}s speedup={cold_time/warm_time:.2f}x')

if __name__=='__main__':
    main()
