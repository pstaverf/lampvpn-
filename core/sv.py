from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .cfg import cfg
from .md import Pay, Plan, Promo, Ref, Sub, Usr
from .mz import mz


class SvErr(Exception):
    pass


def nw() -> datetime:
    return datetime.now(timezone.utc)


def am(p: Plan, prov: str, pct: int = 0) -> Decimal:
    if prov == "stars":
        return Decimal(p.pr_star)
    v = p.pr_usdt if prov == "cp" else p.pr
    if pct:
        v = (v * (100 - pct) / 100).quantize(Decimal("0.01"))
    return v


async def gu(
    s: AsyncSession, tg_id: int, un: str | None, lang: str | None, ref: int | None = None
) -> Usr:
    u = (await s.execute(select(Usr).where(Usr.tg_id == tg_id))).scalar_one_or_none()
    if u is not None:
        if un and u.un != un:
            u.un = un
        return u
    u = Usr(
        tg_id=tg_id,
        un=un,
        lang=(lang or "ru")[:8],
        ref_by=ref,
        bal=Decimal("0"),
        bn=False,
        tr=False,
    )
    s.add(u)
    await s.flush()
    if ref:
        s.add(Ref(uid=u.id, inv=ref, bonus=Decimal("0")))
        await s.flush()
    return u


async def cur(s: AsyncSession, uid: int):
    q = (
        select(Sub, Plan)
        .join(Plan, Plan.id == Sub.pid)
        .where(Sub.uid == uid)
        .order_by(Sub.id.desc())
        .limit(1)
    )
    return (await s.execute(q)).first()


async def ac(s: AsyncSession, u: Usr, p: Plan) -> Sub:
    now = nw()
    b = (
        await s.execute(
            select(Sub).where(Sub.uid == u.id).order_by(Sub.id.desc()).limit(1)
        )
    ).scalar_one_or_none()
    base = b.ex if b is not None and b.st == "active" and b.ex > now else now
    ex = base + timedelta(days=p.days)
    un = b.mz_un if b is not None else f"u{u.id}"
    if b is None:
        b = Sub(uid=u.id, pid=p.id, mz_un=un, st="active", ex=ex)
        s.add(b)
    else:
        b.pid = p.id
        b.st = "active"
        b.ex = ex
    await s.flush()
    ts = int(ex.timestamp())
    if await mz.gu(un) is None:
        await mz.cu(un, ts, p.gb, f"{u.tg_id}")
    else:
        await mz.mu(un, ex=ts, gb=p.gb, st="active")
        await mz.ru(un)
    return b


async def tl(s: AsyncSession, u: Usr) -> Sub:
    if u.tr:
        raise SvErr("trial used")
    p = (await s.execute(select(Plan).where(Plan.tr.is_(True)))).scalar_one_or_none()
    if p is None:
        raise SvErr("trial off")
    u.tr = True
    return await ac(s, u, p)


async def pc(s: AsyncSession, cd: str) -> Promo:
    p = (await s.execute(select(Promo).where(Promo.cd == cd))).scalar_one_or_none()
    if p is None:
        raise SvErr("promo")
    if p.lim > 0 and p.used >= p.lim:
        raise SvErr("promo used")
    if p.ex is not None and p.ex <= nw():
        raise SvErr("promo expired")
    return p


async def np(
    s: AsyncSession,
    u: Usr,
    p: Plan,
    prov: str,
    cur_: str,
    a: Decimal,
    promo: str | None = None,
) -> Pay:
    r = Pay(
        uid=u.id,
        pid=p.id,
        prov=prov,
        amt=a,
        cur=cur_,
        promo=promo,
        st="new",
        ext_id=f"t:{uuid4().hex}",
    )
    s.add(r)
    await s.flush()
    return r


async def pf(s: AsyncSession, ext: str) -> Pay | None:
    r = (
        await s.execute(select(Pay).where(Pay.ext_id == ext).with_for_update())
    ).scalar_one_or_none()
    if r is None or r.st == "paid":
        return r
    p = await s.get(Plan, r.pid)
    u = await s.get(Usr, r.uid)
    if u is None or p is None:
        return r
    await ac(s, u, p)
    r.st = "paid"
    if u.ref_by:
        b = (p.pr * cfg.ref_pct / 100).quantize(Decimal("0.01"))
        iv = await s.get(Usr, u.ref_by)
        if iv is not None:
            iv.bal = (iv.bal or Decimal("0")) + b
        rf = (await s.execute(select(Ref).where(Ref.uid == u.id))).scalar_one_or_none()
        if rf is not None:
            rf.bonus = (rf.bonus or Decimal("0")) + b
    if r.promo:
        pm = (
            await s.execute(
                select(Promo).where(Promo.cd == r.promo).with_for_update()
            )
        ).scalar_one_or_none()
        if pm is not None:
            pm.used += 1
    await s.flush()
    return r
