import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from core import rd as rdd
from core.cfg import cfg
from core.db import cl
from core.mz import mz
from core.nt import clb
from core.pa.cp import cp

from .hd import r


async def main() -> None:
    b = Bot(cfg.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    d = Dispatcher()
    d.include_router(r)
    await b.set_my_commands(
        [BotCommand(command="start", description="Меню и подписка")]
    )
    try:
        await d.start_polling(b, allowed_updates=d.resolve_used_update_types())
    finally:
        await b.session.close()
        await mz.cl()
        await cp.cl()
        await clb()
        await rdd.cr()
        await cl()


if __name__ == "__main__":
    logging.basicConfig(level=cfg.log_level)
    asyncio.run(main())
