from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.types import LabeledPrice

from .cfg import cfg

bt: Bot | None = None


def gb() -> Bot:
    global bt
    if bt is None:
        bt = Bot(cfg.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    return bt


async def tx(tg_id: int, tx_: str) -> None:
    try:
        await gb().send_message(tg_id, tx_)
    except TelegramAPIError:
        pass


async def li(nm: str, pl: str, pr: int) -> str:
    return await gb().create_invoice_link(
        title=nm[:32],
        description=nm[:255],
        payload=pl,
        currency="XTR",
        prices=[LabeledPrice(label=nm[:32], amount=pr)],
    )


async def clb() -> None:
    global bt
    if bt is not None:
        await bt.session.close()
        bt = None
