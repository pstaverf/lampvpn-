import asyncio
import random
from typing import Any

import httpx

from .cfg import cfg


class MzErr(Exception):
    pass


class Mz:
    def __init__(self) -> None:
        self.c = httpx.AsyncClient(
            base_url=cfg.mz_url.rstrip("/"),
            timeout=httpx.Timeout(cfg.mz_timeout, connect=cfg.mz_timeout),
        )
        self.tk: str | None = None
        self.l = asyncio.Lock()

    async def cl(self) -> None:
        await self.c.aclose()

    def px(self) -> dict:
        return {
            p.strip(): ({"flow": cfg.mz_flow} if p.strip() == "vless" else {})
            for p in cfg.mz_proxies.split(",")
            if p.strip()
        }

    def ib(self) -> dict:
        t = [x.strip() for x in cfg.mz_inbounds.split(",") if x.strip()]
        return {"vless": t} if t else {}

    async def au(self) -> str:
        async with self.l:
            if self.tk:
                return self.tk
            r = await self.c.post(
                "/api/admin/token",
                data={"username": cfg.mz_user, "password": cfg.mz_pass},
            )
            if r.status_code != 200:
                raise MzErr(f"auth {r.status_code}")
            self.tk = r.json()["access_token"]
            return self.tk

    async def rq(self, m: str, p: str, **kw: Any) -> httpx.Response:
        last: Exception | None = None
        for i in range(cfg.mz_retry):
            if i:
                await asyncio.sleep(0.3 * 2 ** i + random.random() * 0.2)
            try:
                r = await self.c.request(
                    m, p, headers={"Authorization": f"Bearer {await self.au()}"}, **kw
                )
                if r.status_code == 401:
                    self.tk = None
                    r = await self.c.request(
                        m, p, headers={"Authorization": f"Bearer {await self.au()}"}, **kw
                    )
            except (httpx.TransportError, httpx.TimeoutException) as x:
                last = x
                continue
            if r.status_code >= 500:
                last = MzErr(f"{m} {p} {r.status_code} {r.text[:200]}")
                continue
            if r.status_code >= 400:
                raise MzErr(f"{m} {p} {r.status_code} {r.text[:200]}")
            return r
        raise MzErr(str(last) if last else f"{m} {p} failed")

    async def cu(self, un: str, ex: int, gb: int, note: str = "") -> dict:
        b: dict = {
            "username": un,
            "proxies": self.px(),
            "expire": ex,
            "data_limit": gb * 1024 ** 3 if gb > 0 else 0,
            "data_limit_reset_strategy": "no_reset",
            "status": "active",
            "note": note[:280],
        }
        ib = self.ib()
        if ib:
            b["inbounds"] = ib
        r = await self.rq("POST", "/api/user", json=b)
        return r.json()

    async def mu(self, un: str, ex: int | None = None, gb: int | None = None, st: str | None = None) -> dict:
        b: dict = {}
        if ex is not None:
            b["expire"] = ex
        if gb is not None:
            b["data_limit"] = gb * 1024 ** 3 if gb > 0 else 0
        if st:
            b["status"] = st
        r = await self.rq("PUT", f"/api/user/{un}", json=b)
        return r.json()

    async def ru(self, un: str) -> None:
        await self.rq("POST", f"/api/user/{un}/reset")

    async def du(self, un: str) -> None:
        try:
            await self.rq("DELETE", f"/api/user/{un}")
        except MzErr as x:
            if " 404" not in str(x):
                raise

    async def gu(self, un: str) -> dict | None:
        try:
            r = await self.rq("GET", f"/api/user/{un}")
        except MzErr as x:
            if " 404" in str(x):
                return None
            raise
        return r.json()

    async def gs(self, un: str) -> str:
        u = await self.gu(un)
        if not u:
            raise MzErr(f"no user {un}")
        p = u.get("subscription_url") or ""
        return p if p.startswith("http") else f"https://{cfg.mz_sub_host}{p}"

    async def nd(self) -> list[dict]:
        r = await self.rq("GET", "/api/nodes")
        return r.json()


mz = Mz()
