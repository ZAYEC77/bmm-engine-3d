"""Optional content-addressed BREP cache for pure shape generators."""
import functools
import hashlib
import importlib.metadata
import inspect
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

import cadquery as cq

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def environment():
    return [sys.version,platform.machine(),*[importlib.metadata.version(x) for x in ('cadquery','cadquery-ocp')]]

def generator_inputs(fn,seen=None):
    """Follow global functions and values actually referenced by bytecode.
    Unknown values fail closed; module dependencies are covered by environment.
    """
    import types
    seen=set() if seen is None else seen
    if fn in seen: return ['recursive',fn.__qualname__]
    seen.add(fn)
    def names(code):
        out=set(code.co_names)
        for c in code.co_consts:
            if isinstance(c,types.CodeType): out.update(names(c))
        return out
    values={}
    for name in sorted(names(fn.__code__)):
        if name not in fn.__globals__: continue
        v=fn.__globals__[name]
        if isinstance(v,types.FunctionType):
            original=getattr(v,'__wrapped__',v)
            values[name]=generator_inputs(original,seen.copy())
        elif isinstance(v,types.ModuleType):
            if v.__name__ not in ('math','cadquery'):
                raise TypeError(f'unsupported module {v.__name__}')
            values[name]=v.__name__
        else:
            # Entire referenced dictionaries are hashed conservatively.
            json.dumps(v,allow_nan=False)
            values[name]=v
    return [inspect.getsource(fn),values]

def cached_shape(fn):
    @functools.wraps(fn)
    def wrapper(*args,**kwargs):
        directory=os.environ.get('BMM_CAD_CACHE')
        if not directory: return fn(*args,**kwargs)
        try:
            key=digest(['brep-v1',environment(),generator_inputs(fn),args,kwargs])
        except (TypeError,ValueError,OSError):
            return fn(*args,**kwargs)
        root=Path(directory); root.mkdir(parents=True,exist_ok=True)
        path=root/(key+'.brep')
        if path.exists():
            try:
                shape=cq.Shape.importBrep(str(path))
                if shape.isValid() and len(shape.Solids())==1:
                    print(f'CAD cache hit {fn.__name__} {key[:12]}',flush=True)
                    return cq.Workplane('XY').newObject([shape])
            except Exception:
                pass
        q=fn(*args,**kwargs)
        shape=q.val()
        if not shape.isValid() or len(shape.Solids())!=1: return q
        with tempfile.NamedTemporaryFile(dir=root,suffix='.brep',delete=False) as f:
            tmp=Path(f.name)
        try:
            if not shape.exportBrep(str(tmp)):
                raise RuntimeError('BREP export failed')
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)
        print(f'CAD cache miss {fn.__name__} {key[:12]}',flush=True)
        # Cold and warm consumers must see the same deserialized topology.
        # Read the same representation on both paths before applying placements.
        shape=cq.Shape.importBrep(str(path))
        if not shape.isValid() or len(shape.Solids())!=1:
            raise RuntimeError('invalid BREP round trip')
        return cq.Workplane('XY').newObject([shape])
    return wrapper
