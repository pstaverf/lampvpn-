from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core import rd as rdd
from core.cfg import cfg
from core.db import cl
from core.mz import mz
from core.nt import clb
from core.pa.cp import cp

from . import bg, rt, wh


@asynccontextmanager
async def lf(a: FastAPI):
    bg.st()
    yield
    await bg.sp()
    await mz.cl()
    await cp.cl()
    await clb()
    await rdd.cr()
    await cl()


app = FastAPI(title="LampVPN", lifespan=lf)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.webapp_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(rt.r)
app.include_router(wh.r)
