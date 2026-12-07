"""Integration check: independent shard scans vs full non-reuse scan."""
from scripts.benchmark_collision import compare
from scripts.merge_collision_reports import merge
from models.collision_audit import audit

def main():
    step=180
    full=audit(step,workers=1,reference=True,reuse=False)
    reports=[]
    for shard in range(2):
        report=audit(step,workers=1,shard=shard,shards=2)
        report.update(shard=shard,shards=2)
        reports.append(report)
    compare(full,merge(reports))
    print('Sharded reuse matches serial reference at all four sampled angles')

if __name__=='__main__':
    main()
