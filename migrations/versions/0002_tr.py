"""trial

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01 00:10:00
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "usr",
        sa.Column("tr", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "plan",
        sa.Column("tr", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_index("ux_plan_tr", "plan", ["tr"], unique=True, postgresql_where=sa.text("tr"))
    op.execute(
        "insert into plan (nm, days, gb, dev, pr, pr_usdt, pr_star, act, tr) "
        "values ('Пробный доступ', 3, 0, 1, 0, 0, 0, false, true)"
    )


def downgrade() -> None:
    op.execute("delete from plan where tr")
    op.drop_index("ux_plan_tr", table_name="plan")
    op.drop_column("plan", "tr")
    op.drop_column("usr", "tr")
