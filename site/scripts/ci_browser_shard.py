"""Playwright CI shard layout: four shards by page kind (group). Shard 0 runs hub-global checks."""

SHARD_COUNT = 4
KINDS_BY_SHARD = (
    frozenset({"apps", "courses"}),
    frozenset({"games", "guides"}),
    frozenset({"recipes", "references"}),
    frozenset({"tools"}),
)


def kinds_for_shard(shard: int) -> frozenset:
    if shard < 0 or shard >= SHARD_COUNT:
        raise ValueError("shard must be 0..%d" % (SHARD_COUNT - 1))
    return KINDS_BY_SHARD[shard]


def runs_hub(shard: int) -> bool:
    return shard == 0