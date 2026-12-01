import asyncio

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

import core.md
from core.cfg import cfg
from core.db import Bs

t = Bs.metadata


def off() -> None:
    context.configure(
        url=cfg.ds,
        target_metadata=t,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def on(c) -> None:
    context.configure(connection=c, target_metadata=t, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run() -> None:
    e = create_async_engine(cfg.ds, poolclass=pool.NullPool)
    async with e.connect() as c:
        await c.run_sync(on)
    await e.dispose()


if context.is_offline_mode():
    off()
else:
    asyncio.run(run())
