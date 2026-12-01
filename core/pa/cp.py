import asyncio
import hashlib
import hmac
import random
from typing import Any

import httpx

from ..cfg import cfg


class CpErr(Exception):
    pass


def vf(raw: bytes, sig: str) -> bool:
    k = hashlib.sha256(cfg.cp_token.encode()).digest()
    h = hmac.new(k, raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(h, sig or "")


class Cp:
    def __init__(self) -> None:
        self.c = httpx.AsyncClient(
            base_url=cfg.cp_api.rstrip("/"),
            timeout=httpx.Timeout(20, connect=10),
        )

    async def cl(self) -> None:
        await self.c.aclose()

    async def rq(self, m: str, p: str, **kw: Any) -> dict:
        last: Exception | None = None
        for i in range(3):
            if i:
                await asyncio.sleep(0.3 * 2 ** i + random.random() * 0.2)
            try:
                r = await self.c.request(
                    m, p, headers={"Crypto-Pay-API-Token": cfg.cp_token}, **kw
                )
            except (httpx.TransportError, httpx.TimeoutException) as x:
                last = x
                continue
            if r.status_code >= 500:
                last = CpErr(f"{p} {r.status_code}")
                continue
            if r.status_code >= 400:
                raise CpErr(f"{p} {r.status_code} {r.text[:200]}")
            d = r.json()
            if not d.get("ok"):
                raise CpErr(str(d.get("error")))
            return d["result"]
        raise CpErr(str(last) if last else f"{p} failed")

    async def ti(self, amt: str, desc: str, pl: str) -> dict:
        b = {
            "asset": cfg.cp_asset,
            "amount": amt,
            "description": desc[:1024],
            "payload": pl,
            "expires_in": 3600,
            "paid_btn_name": "openBot",
            "paid_btn_url": f"https://t.me/{cfg.bot_username}",
        }
        return await self.rq("POST", "/createInvoice", json=b)

    async def gi(self, iid: str | int) -> dict | None:
        d = await self.rq("POST", "/getInvoices", json={"invoice_ids": str(iid)})
        it = d.get("items") or []
        return it[0] if it else None


cp = Cp()
