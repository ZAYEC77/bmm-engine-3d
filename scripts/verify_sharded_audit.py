"""Integration check: independent shard scans vs full non-reuse scan."""
import argparse
import json
from pathlib import Path
from scripts.benchmark_collision import compare
from scripts.merge_collision_reports import merge
from models.collision_audit import audit

def candidate():
    step=180
    reports=[]
    for shard in range(2):
        report=audit(step,workers=1,shard=shard,shards=2)
        report.update(shard=shard,shards=2)
        reports.append(report)
    return merge(reports)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-output',type=Path)
    args=parser.parse_args()
    if args.candidate_output:
        args.candidate_output.write_text(json.dumps(candidate(),indent=2)+'\n')
        return
    full=audit(180,workers=1,reference=True,reuse=False)
    compare(full,candidate())
    print('Sharded reuse matches serial reference at all sampled angles')

if __name__=='__main__':
    main()
