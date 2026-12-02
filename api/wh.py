import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from core import sv
from core.db import gdb
from core.md import Pay
from core.pa.cp import vf

r = APIRouter()


@r.post("/wh/cb")
async def cb(
    req: Request,
    s: AsyncSession = Depends(gdb),
    crypto_pay_api_signature: str = Header(""),
) -> dict:
    raw = await req.body()
    if not vf(raw, crypto_pay_api_signature):
        raise HTTPException(403, "sig")
    try:
        d = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "json")
    if d.get("update_type") != "invoice_paid":
        return {"ok": True}
    inv = d.get("payload") or {}
    pl = str(inv.get("payload") or "")
    if pl.startswith("p") and pl[1:].isdigit():
        p = await s.get(Pay, int(pl[1:]))
        if p is not None:
            await sv.pf(s, p.ext_id)
            await s.commit()
            return {"ok": True}
    ext = str(inv.get("invoice_id") or "")
    if ext:
        await sv.pf(s, ext)
        await s.commit()
    return {"ok": True}
