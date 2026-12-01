from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .cfg import cfg


class Bs(DeclarativeBase):
    pass


eng = create_async_engine(
    cfg.ds,
    pool_size=cfg.db_pool,
    max_overflow=0,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=bool(cfg.db_echo),
)

sf = async_sessionmaker(eng, expire_on_commit=False, autoflush=False)


async def gdb() -> AsyncIterator[AsyncSession]:
    async with sf() as s:
        try:
            yield s
        except Exception:
            await s.rollback()
            raise


async def cl() -> None:
    await eng.dispose()
