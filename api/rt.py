from aiogram.exceptions import TelegramAPIError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core import sv
from core.cfg import cfg
from core.db import gdb
from core.md import Pay, Plan, Ref, Usr
from core.mz import MzErr, mz
from core.nt import li
from core.pa.cp import CpErr, cp

from .dp import cu

r = APIRouter(prefix="/api")


class Pi(BaseModel):
    pid: int
    prov: str = "cp"
    promo: str | None = None


class Qi(BaseModel):
    cd: str = Field(min_length=1, max_length=32)


@r.get("/me")
async def me(s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    row = await sv.cur(s, u.id)
    sb = None
    if row is not None:
        b, p = row
        sb = {
            "active": b.st == "active" and b.ex > sv.nw(),
            "plan": p.nm,
            "expires": b.ex.isoformat(),
        }
    return {
        "id": u.id,
        "tg_id": u.tg_id,
        "username": u.un,
        "lang": u.lang,
        "bal": f"{u.bal:.2f}",
        "trial": not u.tr,
        "ref_link": f"https://t.me/{cfg.bot_username}?start=r{u.tg_id}",
        "sub": sb,
    }


@r.get("/plans")
async def plans(s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> list:
    rows = (
        await s.execute(
            select(Plan).where(Plan.act.is_(True)).order_by(Plan.days, Plan.id)
        )
    ).scalars().all()
    return [
        {
            "id": p.id,
            "nm": p.nm,
            "days": p.days,
            "gb": p.gb,
            "dev": p.dev,
            "pr": str(p.pr),
            "pr_usdt": str(p.pr_usdt),
            "pr_star": p.pr_star,
        }
        for p in rows
    ]


@r.get("/sub")
async def sub(s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    row = await sv.cur(s, u.id)
    if row is None:
        return {"active": False}
    b, p = row
    now = sv.nw()
    act = b.st == "active" and b.ex > now
    url = None
    if act:
        try:
            url = await mz.gs(b.mz_un)
        except MzErr:
            url = None
    return {
        "active": act,
        "plan": p.nm,
        "expires": b.ex.isoformat(),
        "days": max(0, (b.ex - now).days),
        "gb": p.gb,
        "dev": p.dev,
        "url": url,
    }


@r.post("/trial")
async def trial(s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    try:
        b = await sv.tl(s, u)
    except sv.SvErr as x:
        await s.rollback()
        raise HTTPException(400, str(x))
    except MzErr:
        await s.rollback()
        raise HTTPException(502, "vpn")
    await s.commit()
    return {"active": True, "expires": b.ex.isoformat()}


@r.post("/pay")
async def pay(i: Pi, s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    p = await s.get(Plan, i.pid)
    if p is None or not p.act:
        raise HTTPException(404, "plan")
    pm = None
    if i.promo:
        try:
            pm = await sv.pc(s, i.promo.strip())
        except sv.SvErr as x:
            raise HTTPException(400, str(x))
    pct = pm.pct if pm else 0
    a = sv.am(p, i.prov, pct)
    if i.prov == "bal":
        if u.bal < a:
            raise HTTPException(400, "balance")
        r_ = await sv.np(s, u, p, "bal", "RUB", a, pm.cd if pm else None)
        u.bal -= a
        try:
            await sv.pf(s, r_.ext_id)
        except MzErr:
            await s.rollback()
            raise HTTPException(502, "vpn")
        await s.commit()
        return {"id": r_.id, "st": "paid"}
    if i.prov == "cp":
        r_ = await sv.np(s, u, p, "cp", cfg.cp_asset, a, pm.cd if pm else None)
        await s.commit()
        try:
            d = await cp.ti(str(a), p.nm, f"p{r_.id}")
        except CpErr:
            r_.st = "failed"
            await s.commit()
            raise HTTPException(502, "pay")
        r_.ext_id = str(d["invoice_id"])
        await s.commit()
        return {
            "id": r_.id,
            "st": "new",
            "url": d.get("bot_invoice_url") or d.get("mini_app_invoice_url"),
        }
    if i.prov == "stars":
        r_ = await sv.np(s, u, p, "stars", "XTR", a)
        await s.commit()
        try:
            url = await li(p.nm, f"p{r_.id}", p.pr_star)
        except TelegramAPIError:
            r_.st = "failed"
            await s.commit()
            raise HTTPException(502, "pay")
        return {"id": r_.id, "st": "new", "url": url}
    raise HTTPException(400, "provider")


@r.get("/pay/{pid}")
async def pay_g(pid: int, s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    p = await s.get(Pay, pid)
    if p is None or p.uid != u.id:
        raise HTTPException(404, "pay")
    return {"id": p.id, "st": p.st, "amt": str(p.amt), "cur": p.cur}


@r.get("/ref")
async def ref(s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    n = (
        await s.execute(select(func.count()).select_from(Usr).where(Usr.ref_by == u.id))
    ).scalar_one()
    b = (
        await s.execute(select(func.coalesce(func.sum(Ref.bonus), 0)).where(Ref.inv == u.id))
    ).scalar_one()
    return {
        "link": f"https://t.me/{cfg.bot_username}?start=r{u.tg_id}",
        "count": int(n),
        "bonus": str(b),
        "pct": cfg.ref_pct,
    }


@r.post("/promo")
async def promo(i: Qi, s: AsyncSession = Depends(gdb), u: Usr = Depends(cu)) -> dict:
    try:
        p = await sv.pc(s, i.cd.strip())
    except sv.SvErr as x:
        raise HTTPException(400, str(x))
    return {"cd": p.cd, "pct": p.pct}
