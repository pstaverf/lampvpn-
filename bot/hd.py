from datetime import datetime
from decimal import Decimal
from html import escape
from urllib.parse import quote
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy import func, select

from core import sv
from core.cfg import cfg
from core.db import sf
from core.md import Pay, Plan, Ref, Usr
from core.mz import MzErr, mz

from . import kb

r = Router()
tz = ZoneInfo(cfg.tz)


def dt(d: datetime) -> str:
    return d.astimezone(tz).strftime("%d.%m.%Y %H:%M")


def mt(u: Usr) -> str:
    b = u.bal or Decimal("0")
    return f"<b>LampVPN</b>\nВаш баланс: <b>{b:.2f} ₽</b>"


async def uu(s, fu) -> Usr:
    return await sv.gu(s, fu.id, fu.username, fu.language_code)


async def vw(s, u: Usr) -> tuple[str, InlineKeyboardMarkup]:
    row = await sv.cur(s, u.id)
    if row is None:
        return "Подписки пока нет. Выберите тариф.", kb.ns()
    b, p = row
    if b.st != "active" or b.ex <= sv.nw():
        return (
            f"Подписка «{escape(p.nm)}» неактивна.\n"
            "Продлите доступ, чтобы снова подключиться.",
            kb.ns(),
        )
    url = None
    try:
        url = await mz.gs(b.mz_un)
    except MzErr:
        url = None
    t = f"Подписка «{escape(p.nm)}» активна до <b>{dt(b.ex)}</b>."
    if url:
        t += f"\n\nДобавьте ссылку в Happ:\n<code>{escape(url)}</code>"
    else:
        t += "\n\nСсылка временно недоступна, попробуйте позже."
    return t, kb.sb(url)


@r.message(CommandStart())
async def st(m: Message, command: CommandObject) -> None:
    a = (command.args or "").strip()
    ref = None
    if len(a) > 1 and a[0] == "r" and a[1:].isdigit():
        async with sf() as s:
            q = (
                await s.execute(select(Usr).where(Usr.tg_id == int(a[1:])))
            ).scalar_one_or_none()
            if q is not None and q.tg_id != m.from_user.id:
                ref = q.id
    async with sf() as s:
        u = await sv.gu(s, m.from_user.id, m.from_user.username, m.from_user.language_code, ref)
        await s.commit()
    await m.answer(mt(u), reply_markup=kb.mn(not u.tr))


@r.callback_query(F.data == "menu")
async def mn(cb: CallbackQuery) -> None:
    async with sf() as s:
        u = await uu(s, cb.from_user)
        await s.commit()
    await cb.message.edit_text(mt(u), reply_markup=kb.mn(not u.tr))


@r.callback_query(F.data == "sub")
async def cs(cb: CallbackQuery) -> None:
    async with sf() as s:
        u = await uu(s, cb.from_user)
        await s.commit()
        t, k = await vw(s, u)
    await cb.message.edit_text(t, reply_markup=k)


@r.callback_query(F.data == "plans")
async def pl(cb: CallbackQuery) -> None:
    async with sf() as s:
        await uu(s, cb.from_user)
        await s.commit()
        rows = (
            await s.execute(
                select(Plan).where(Plan.act.is_(True)).order_by(Plan.days, Plan.id)
            )
        ).scalars().all()
    if not rows:
        await cb.message.edit_text("Тарифы временно недоступны.", reply_markup=kb.bk())
        return
    await cb.message.edit_text(
        "Выберите тариф. Оплата звёздами Telegram.", reply_markup=kb.pl(rows)
    )


@r.callback_query(F.data.startswith("buy:"))
async def by(cb: CallbackQuery) -> None:
    a = cb.data.split(":", 1)[1]
    if not a.isdigit():
        await cb.answer("Тариф недоступен", show_alert=True)
        return
    async with sf() as s:
        u = await uu(s, cb.from_user)
        p = await s.get(Plan, int(a))
        if p is None or not p.act:
            await cb.answer("Тариф недоступен", show_alert=True)
            return
        pay = await sv.np(s, u, p, "stars", "XTR", Decimal(p.pr_star))
        await s.commit()
        nm, days, pr, pid = p.nm, p.days, p.pr_star, pay.id
    await cb.bot.send_invoice(
        chat_id=cb.from_user.id,
        title=nm[:32],
        description=f"Доступ LampVPN на {days} дн.",
        payload=f"p{pid}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=nm[:32], amount=pr)],
    )
    await cb.answer()


@r.pre_checkout_query()
async def pk(q: PreCheckoutQuery) -> None:
    pl_ = q.invoice_payload
    if not (pl_.startswith("p") and pl_[1:].isdigit()):
        await q.answer(ok=False, error_message="Неизвестный счёт")
        return
    async with sf() as s:
        p = await s.get(Pay, int(pl_[1:]))
        u = await s.get(Usr, p.uid) if p is not None else None
    if p is None or u is None or u.tg_id != q.from_user.id or p.st == "paid":
        await q.answer(ok=False, error_message="Счёт не найден или уже оплачен")
        return
    await q.answer(ok=True)


@r.message(F.successful_payment)
async def sp(m: Message) -> None:
    p_ = m.successful_payment
    pl_ = p_.invoice_payload
    if not (pl_.startswith("p") and pl_[1:].isdigit()):
        return
    async with sf() as s:
        p = await s.get(Pay, int(pl_[1:]))
        if p is None:
            return
        u = await s.get(Usr, p.uid)
        if u is None or u.tg_id != m.from_user.id:
            return
        try:
            await sv.pf(s, p.ext_id)
        except MzErr:
            await s.rollback()
            await m.answer("Оплата получена, но VPN не ответил. Напишите в поддержку.")
            return
        await s.commit()
        t, k = await vw(s, u)
    await m.answer(f"✅ Оплата получена.\n\n{t}", reply_markup=k)


@r.callback_query(F.data == "trial")
async def tr(cb: CallbackQuery) -> None:
    async with sf() as s:
        u = await uu(s, cb.from_user)
        await s.commit()
        try:
            b = await sv.tl(s, u)
        except sv.SvErr as x:
            await s.rollback()
            await cb.answer(str(x), show_alert=True)
            return
        except MzErr:
            await s.rollback()
            await cb.answer("VPN недоступен, попробуйте позже", show_alert=True)
            return
        await s.commit()
        t, k = await vw(s, u)
    await cb.message.edit_text(f"🎁 Пробный доступ активен.\n\n{t}", reply_markup=k)


@r.callback_query(F.data == "ref")
async def rf(cb: CallbackQuery) -> None:
    async with sf() as s:
        u = await uu(s, cb.from_user)
        await s.commit()
        n = (
            await s.execute(
                select(func.count()).select_from(Usr).where(Usr.ref_by == u.id)
            )
        ).scalar_one()
        b = (
            await s.execute(
                select(func.coalesce(func.sum(Ref.bonus), 0)).where(Ref.inv == u.id)
            )
        ).scalar_one()
        tg = u.tg_id
    link = f"https://t.me/{cfg.bot_username}?start=r{tg}"
    share = (
        f"https://t.me/share/url?url={quote(link, safe='')}"
        f"&text={quote('LampVPN — быстрый VPN', safe='')}"
    )
    t = (
        "<b>👥 Реферальная программа</b>\n"
        f"Приглашайте друзей и получайте {cfg.ref_pct}% с каждой их покупки.\n\n"
        f"Приглашено: <b>{n}</b>\nЗаработано: <b>{b:.2f} ₽</b>\n\n"
        f"Ваша ссылка:\n<code>{escape(link)}</code>"
    )
    k = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📤 Поделиться", url=share)],
            [InlineKeyboardButton(text="⬅️ Меню", callback_data="menu")],
        ]
    )
    await cb.message.edit_text(t, reply_markup=k)
