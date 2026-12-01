from redis.asyncio import Redis, from_url

from .cfg import cfg

rd: Redis | None = None


def gr() -> Redis:
    global rd
    if rd is None:
        rd = from_url(cfg.rs, encoding="utf-8", decode_responses=True, max_connections=64)
    return rd


async def gk(k: str) -> str | None:
    return await gr().get(k)


async def sk(k: str, v: str, t: int) -> None:
    await gr().set(k, v, ex=t)


async def dk(k: str) -> None:
    await gr().delete(k)


async def cr() -> None:
    global rd
    if rd is not None:
        await rd.aclose()
        rd = None
