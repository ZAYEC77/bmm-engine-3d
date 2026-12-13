"""Fail closed on incomplete or inconsistent collision shards."""
import argparse
import json
import math
from pathlib import Path

def merge(reports):
    if not reports:
        raise ValueError('no reports')
    first=reports[0]
    fields=('schema','step_deg','threshold_mm3','equivalent_cycle_deg','components','shards')
    if any(any(r[k]!=first[k] for k in fields) for r in reports):
        raise ValueError('inconsistent metadata')
    if sorted(r['shard'] for r in reports)!=list(range(first['shards'])):
        raise ValueError('missing or duplicate shard')
    step=first['step_deg']
    if not isinstance(step,int) or step<=0 or 720%step or first['equivalent_cycle_deg']!=720:
        raise ValueError('invalid cycle')
    from models.audit_schedule import shard_angles
    expected=list(range(0,721,step))
    for r in reports:
        if r['sample_angles_deg']!=shard_angles(step,r['shard'],r['shards']):
            raise ValueError('invalid shard coverage')
    if sorted(a for r in reports for a in r['sample_angles_deg'])!=expected:
        raise ValueError('missing or duplicate angle')
    result={}
    for r in reports:
        seen=set()
        for x in r['collision_pairs']:
            key=tuple(x['parts'])
            a=x['angle_deg']; v=x['max_overlap_mm3']; n=x['samples']
            if len(key)!=2 or key[0]>=key[1] or key in seen or not math.isfinite(v) or v<=first['threshold_mm3']:
                raise ValueError('invalid collision')
            if a is None:
                if r['shard']!=0 or n!=1: raise ValueError('invalid static collision')
            elif a not in r['sample_angles_deg'] or not isinstance(n,int) or not 1<=n<=len(r['sample_angles_deg']):
                raise ValueError('invalid sample')
            seen.add(key)
            if key not in result: result[key]=dict(x)
            else:
                old=result[key]
                if a is None or old['angle_deg'] is None: raise ValueError('static pair duplicated')
                old['samples']+=n
                if v>old['max_overlap_mm3'] or (v==old['max_overlap_mm3'] and a<old['angle_deg']):
                    old.update(max_overlap_mm3=v,angle_deg=a)
    return {**{k:first[k] for k in fields if k!='shards'},
            'sample_angles_deg':expected,
            'collision_pairs':sorted(result.values(),key=lambda x:(-x['max_overlap_mm3'],x['parts'])),
            'status':'collisions_detected' if result else 'no_sampled_collisions'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    report=merge([json.loads(f.read_text()) for f in sorted(a.directory.glob('**/shard-*.json'))])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(f"Validated {len(report['sample_angles_deg'])} angles; {len(report['collision_pairs'])} colliding pairs")
    for pair in report['collision_pairs']:
        print(f"{pair['parts']}: {pair['max_overlap_mm3']:.6f} mm3 at {pair['angle_deg']} deg")

if __name__=='__main__':
    main()
