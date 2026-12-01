"""init

Revision ID: 0001
Revises:
Create Date: 2026-12-01 00:00:00
"""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usr",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("tg_id", sa.BigInteger(), nullable=False),
        sa.Column("un", sa.String(length=64), nullable=True),
        sa.Column("lang", sa.String(length=8), server_default="ru", nullable=False),
        sa.Column("ref_by", sa.BigInteger(), nullable=True),
        sa.Column("bal", sa.Numeric(precision=10, scale=2), server_default="0", nullable=False),
        sa.Column("bn", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("cr", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["ref_by"], ["usr.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tg_id"),
    )
    op.create_index("ix_usr_ref_by", "usr", ["ref_by"], unique=False)

    op.create_table(
        "plan",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("nm", sa.String(length=64), nullable=False),
        sa.Column("days", sa.Integer(), nullable=False),
        sa.Column("gb", sa.Integer(), server_default="0", nullable=False),
        sa.Column("dev", sa.Integer(), server_default="1", nullable=False),
        sa.Column("pr", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("pr_usdt", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("pr_star", sa.Integer(), nullable=False),
        sa.Column("act", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "sub",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("uid", sa.BigInteger(), nullable=False),
        sa.Column("pid", sa.BigInteger(), nullable=False),
        sa.Column("mz_un", sa.String(length=64), nullable=False),
        sa.Column("st", sa.String(length=16), server_default="active", nullable=False),
        sa.Column("ex", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cr", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("st in ('active','expired','off')", name="ck_sub_st"),
        sa.ForeignKeyConstraint(["pid"], ["plan.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uid"], ["usr.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("mz_un"),
    )
    op.create_index("ix_sub_ex", "sub", ["ex"], unique=False)
    op.create_index("ix_sub_uid", "sub", ["uid"], unique=False)

    op.create_table(
        "pay",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("uid", sa.BigInteger(), nullable=False),
        sa.Column("pid", sa.BigInteger(), nullable=False),
        sa.Column("prov", sa.String(length=16), nullable=False),
        sa.Column("amt", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("cur", sa.String(length=8), nullable=False),
        sa.Column("st", sa.String(length=16), server_default="new", nullable=False),
        sa.Column("ext_id", sa.String(length=128), nullable=False),
        sa.Column("cr", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("st in ('new','paid','failed')", name="ck_pay_st"),
        sa.ForeignKeyConstraint(["pid"], ["plan.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uid"], ["usr.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ext_id"),
    )
    op.create_index("ix_pay_st", "pay", ["st"], unique=False)
    op.create_index("ix_pay_uid", "pay", ["uid"], unique=False)

    op.create_table(
        "ref",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("uid", sa.BigInteger(), nullable=False),
        sa.Column("inv", sa.BigInteger(), nullable=False),
        sa.Column("bonus", sa.Numeric(precision=10, scale=2), server_default="0", nullable=False),
        sa.Column("cr", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["inv"], ["usr.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uid"], ["usr.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uid"),
    )
    op.create_index("ix_ref_inv", "ref", ["inv"], unique=False)

    op.create_table(
        "promo",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("cd", sa.String(length=32), nullable=False),
        sa.Column("pct", sa.Integer(), nullable=False),
        sa.Column("lim", sa.Integer(), server_default="0", nullable=False),
        sa.Column("used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ex", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cd"),
    )


def downgrade() -> None:
    op.drop_index("ix_ref_inv", table_name="ref")
    op.drop_table("ref")
    op.drop_index("ix_pay_uid", table_name="pay")
    op.drop_index("ix_pay_st", table_name="pay")
    op.drop_table("pay")
    op.drop_index("ix_sub_uid", table_name="sub")
    op.drop_index("ix_sub_ex", table_name="sub")
    op.drop_table("sub")
    op.drop_table("plan")
    op.drop_index("ix_usr_ref_by", table_name="usr")
    op.drop_table("usr")
    op.drop_table("promo")
