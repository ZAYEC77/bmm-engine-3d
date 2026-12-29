"""Persistent exact intersection-volume cache."""
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import sqlite3
import sys
import tempfile
from pathlib import Path

def shape_digest(q):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'shape.brep'
        if not q.val().exportBrep(str(p)):
            raise RuntimeError('cannot fingerprint BREP')
        return hashlib.sha256(p.read_bytes()).hexdigest()

def namespace():
    p=Path(__file__).parent
    return [sys.version,platform.machine(),
            importlib.metadata.version('cadquery'),importlib.metadata.version('cadquery-ocp'),
            *[hashlib.sha256((p/n).read_bytes()).hexdigest() for n in
              ('collision_audit.py','intersection_cache.py','geometry_cache.py')]]

class IntersectionCache:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=60)
        self.db.execute('CREATE TABLE IF NOT EXISTS volumes (key TEXT PRIMARY KEY, volume REAL NOT NULL)')
        self.db.commit()
        self.ns=namespace()
        self.hits=self.misses=0
    def key(self,a,b,pose):
        return hashlib.sha256(json.dumps([self.ns,a,b,pose],separators=(',',':'),allow_nan=False).encode()).hexdigest()
    def volume(self,a,b,pose,compute,*,pair=None):
        key=self.key(a,b,pose)
        row=self.db.execute('SELECT volume FROM volumes WHERE key=?',(key,)).fetchone()
        if row is not None and math.isfinite(row[0]) and row[0]>=0:
            self.hits+=1
            return row[0]
        self.misses+=1
        if os.environ.get('BMM_TRACE_CACHE_MISSES') and self.misses<=25:
            print(f'Intersection cache miss pair={pair} digests={(a,b)} pose={pose} key={key}',flush=True)
        v=compute()
        if not math.isfinite(v) or v<0: raise ValueError('invalid intersection volume')
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO volumes VALUES (?,?)',(key,v))
        return v
    def close(self):
        self.db.close()

def open_cache():
    path=os.environ.get('BMM_COLLISION_CACHE')
    if not path: return None
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    return IntersectionCache(path)
