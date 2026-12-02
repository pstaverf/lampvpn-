from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Bs


class Usr(Bs):
    __tablename__ = "usr"
    __table_args__ = (Index("ix_usr_ref_by", "ref_by"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    un: Mapped[str | None] = mapped_column(String(64))
    lang: Mapped[str] = mapped_column(String(8), server_default="ru")
    ref_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("usr.id", ondelete="SET NULL"))
    bal: Mapped[Decimal] = mapped_column(Numeric(10, 2), server_default="0")
    bn: Mapped[bool] = mapped_column(Boolean, server_default="false")
    tr: Mapped[bool] = mapped_column(Boolean, server_default="false")
    cr: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Plan(Bs):
    __tablename__ = "plan"
    __table_args__ = (Index("ux_plan_tr", "tr", unique=True, postgresql_where=text("tr")),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    nm: Mapped[str] = mapped_column(String(64))
    days: Mapped[int] = mapped_column(Integer)
    gb: Mapped[int] = mapped_column(Integer, server_default="0")
    dev: Mapped[int] = mapped_column(Integer, server_default="1")
    pr: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    pr_usdt: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    pr_star: Mapped[int] = mapped_column(Integer)
    act: Mapped[bool] = mapped_column(Boolean, server_default="true")
    tr: Mapped[bool] = mapped_column(Boolean, server_default="false")


class Sub(Bs):
    __tablename__ = "sub"
    __table_args__ = (
        Index("ix_sub_uid", "uid"),
        Index("ix_sub_ex", "ex"),
        CheckConstraint("st in ('active','expired','off')", name="ck_sub_st"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    uid: Mapped[int] = mapped_column(BigInteger, ForeignKey("usr.id", ondelete="CASCADE"))
    pid: Mapped[int] = mapped_column(BigInteger, ForeignKey("plan.id", ondelete="RESTRICT"))
    mz_un: Mapped[str] = mapped_column(String(64), unique=True)
    st: Mapped[str] = mapped_column(String(16), server_default="active")
    ex: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cr: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Pay(Bs):
    __tablename__ = "pay"
    __table_args__ = (
        Index("ix_pay_uid", "uid"),
        Index("ix_pay_st", "st"),
        CheckConstraint("st in ('new','paid','failed')", name="ck_pay_st"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    uid: Mapped[int] = mapped_column(BigInteger, ForeignKey("usr.id", ondelete="CASCADE"))
    pid: Mapped[int] = mapped_column(BigInteger, ForeignKey("plan.id", ondelete="RESTRICT"))
    prov: Mapped[str] = mapped_column(String(16))
    amt: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    cur: Mapped[str] = mapped_column(String(8))
    promo: Mapped[str | None] = mapped_column(String(32))
    st: Mapped[str] = mapped_column(String(16), server_default="new")
    ext_id: Mapped[str] = mapped_column(String(128), unique=True)
    cr: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Ref(Bs):
    __tablename__ = "ref"
    __table_args__ = (Index("ix_ref_inv", "inv"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    uid: Mapped[int] = mapped_column(BigInteger, ForeignKey("usr.id", ondelete="CASCADE"), unique=True)
    inv: Mapped[int] = mapped_column(BigInteger, ForeignKey("usr.id", ondelete="CASCADE"))
    bonus: Mapped[Decimal] = mapped_column(Numeric(10, 2), server_default="0")
    cr: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Promo(Bs):
    __tablename__ = "promo"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=False), primary_key=True)
    cd: Mapped[str] = mapped_column(String(32), unique=True)
    pct: Mapped[int] = mapped_column(Integer)
    lim: Mapped[int] = mapped_column(Integer, server_default="0")
    used: Mapped[int] = mapped_column(Integer, server_default="0")
    ex: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
