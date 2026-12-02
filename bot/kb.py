from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from core.cfg import cfg


def mn(tr: bool) -> InlineKeyboardMarkup:
    b = [
        [
            InlineKeyboardButton(
                text="🌐 Открыть приложение", web_app=WebAppInfo(url=cfg.webapp_url)
            )
        ],
        [
            InlineKeyboardButton(text="🚀 Моя подписка", callback_data="sub"),
            InlineKeyboardButton(text="💳 Тарифы", callback_data="plans"),
        ],
    ]
    if tr:
        b.append([InlineKeyboardButton(text="🎁 Пробный доступ", callback_data="trial")])
    b.append(
        [
            InlineKeyboardButton(text="👥 Рефералка", callback_data="ref"),
            InlineKeyboardButton(text="🆘 Поддержка", url=cfg.support_url),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=b)


def bk() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Меню", callback_data="menu")]]
    )


def ns() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Тарифы", callback_data="plans")],
            [InlineKeyboardButton(text="⬅️ Меню", callback_data="menu")],
        ]
    )


def sb(url: str | None) -> InlineKeyboardMarkup:
    b = []
    if url:
        b.append([InlineKeyboardButton(text="🔗 Ссылка для Happ", url=url)])
    b.append(
        [
            InlineKeyboardButton(text="💳 Продлить", callback_data="plans"),
            InlineKeyboardButton(text="⬅️ Меню", callback_data="menu"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=b)


def pl(rows) -> InlineKeyboardMarkup:
    b = [
        [
            InlineKeyboardButton(
                text=f"{p.nm} · {p.days} дн · {p.pr_star} ⭐",
                callback_data=f"buy:{p.id}",
            )
        ]
        for p in rows
    ]
    b.append([InlineKeyboardButton(text="⬅️ Меню", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=b)
