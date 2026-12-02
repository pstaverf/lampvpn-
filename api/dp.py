import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core import rd as rdd
from core import sv
from core.cfg import cfg
from core.db import gdb
from core.md import Usr


def vd(raw: str) -> tuple[dict, dict]:
    if not raw:
        raise HTTPException(401, "auth")
    p = dict(parse_qsl(raw, keep_blank_values=True))
    h = p.pop("hash", "")
    k = hmac.new(b"WebAppData", cfg.bot_token.encode(), hashlib.sha256).digest()
    m = "\n".join(f"{a}={b}" for a, b in sorted(p.items()))
    e = hmac.new(k, m.encode(), hashlib.sha256).hexdigest()
    if not h or not hmac.compare_digest(e, h):
        raise HTTPException(401, "auth")
    try:
        ts = int(p.get("auth_date") or 0)
        d = json.loads(p.get("user") or "{}")
    except (ValueError, TypeError):
        raise HTTPException(401, "auth")
    if ts <= 0 or time.time() - ts > 86400 or not d.get("id"):
        raise HTTPException(401, "auth")
    return d, p


async def rl(tg: int) -> None:
    k = f"rl:{tg}"
    n = await rdd.gr().incr(k)
    if n == 1:
        await rdd.gr().expire(k, cfg.api_window)
    if n > cfg.api_rate:
        raise HTTPException(429, "rate")


async def cu(req: Request, s: AsyncSession = Depends(gdb)) -> Usr:
    d, q = vd(req.headers.get("x-init-data") or "")
    tg = int(d["id"])
    await rl(tg)
    ref = None
    sp = str(q.get("start_param") or "")
    if len(sp) > 1 and sp[0] == "r" and sp[1:].isdigit():
        r = (
            await s.execute(select(Usr).where(Usr.tg_id == int(sp[1:])))
        ).scalar_one_or_none()
        if r is not None and r.tg_id != tg:
            ref = r.id
    u = await sv.gu(s, tg, d.get("username"), d.get("language_code"), ref)
    await s.commit()
    return u
