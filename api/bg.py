import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from core import rd as rdd
from core.cfg import cfg
from core.db import sf
from core.md import Sub, Usr
from core.mz import MzErr, mz
from core.nt import tx

log = logging.getLogger("lampvpn.bg")
tk: asyncio.Task | None = None


async def tick() -> None:
    now = datetime.now(timezone.utc)
    async with sf() as s:
        rows = (
            await s.execute(
                select(Sub, Usr)
                .join(Usr, Usr.id == Sub.uid)
                .where(Sub.st == "active", Sub.ex <= now)
            )
        ).all()
        for b, u in rows:
            b.st = "expired"
            try:
                await mz.mu(b.mz_un, st="disabled")
            except MzErr:
                log.warning("marzban disable failed %s", b.mz_un)
            await tx(u.tg_id, "⌛ Подписка истекла. Продлите доступ в приложении.")
        await s.commit()

        if not cfg.wr:
            return
        mx = max(cfg.wr)
        rows = (
            await s.execute(
                select(Sub, Usr)
                .join(Usr, Usr.id == Sub.uid)
                .where(
                    Sub.st == "active",
                    Sub.ex > now,
                    Sub.ex <= now + timedelta(days=mx),
                )
            )
        ).all()
        for b, u in rows:
            d = min(x for x in cfg.wr if b.ex <= now + timedelta(days=x))
            k = f"w:{b.id}:{d}"
            if await rdd.gk(k):
                continue
            await rdd.sk(k, "1", max(3600, int((b.ex - now).total_seconds())))
            await tx(
                u.tg_id,
                f"🔔 Подписка заканчивается через {d} дн. Продлите доступ в приложении.",
            )


async def run() -> None:
    while True:
        try:
            await tick()
        except Exception:
            log.exception("job failed")
        await asyncio.sleep(cfg.job_every)


def st() -> asyncio.Task:
    global tk
    if tk is None or tk.done():
        tk = asyncio.create_task(run())
    return tk


async def sp() -> None:
    global tk
    if tk is not None:
        tk.cancel()
        try:
            await tk
        except asyncio.CancelledError:
            pass
        tk = None
