"""Dependency-free angular partitioning shared by audit and report validation."""
def shard_angles(step,shard,shards):
    # Group matching cranktrain phases, preserving potential cache locality.
    angles=list(range(0,721,step))
    groups={}
    for angle in angles:
        groups.setdefault(angle%360,[]).append(angle)
    return sorted(a for i,g in enumerate(groups.values()) if i%shards==shard for a in g)

