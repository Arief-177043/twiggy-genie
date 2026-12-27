import sqlalchemy as sa
from alembic import op
revision = "0001"
down_revision = None

def upgrade():
    op.create_table("accounts", sa.Column("email", sa.String(), primary_key=True, nullable=False), sa.Column("password", sa.String(), primary_key=False, nullable=False), sa.Column("user_id", sa.String(), primary_key=False, nullable=False), if_not_exists=True)
    op.create_table("confirmations", sa.Column("id", sa.String(), primary_key=True, nullable=False), sa.Column("user_id", sa.String(), primary_key=False, nullable=False), sa.Column("snapshot", sa.String(), primary_key=False, nullable=False), sa.Column("expires", sa.Double(), primary_key=False, nullable=False), sa.Column("used", sa.Boolean(), primary_key=False, nullable=False), if_not_exists=True)
    op.create_table("dishes", sa.Column("id", sa.String(), primary_key=True, nullable=False), sa.Column("data", sa.JSON(), primary_key=False, nullable=False), if_not_exists=True)
    op.create_table("orders", sa.Column("id", sa.String(), primary_key=True, nullable=False), sa.Column("data", sa.JSON(), primary_key=False, nullable=False), if_not_exists=True)
    op.create_table("restaurants", sa.Column("id", sa.String(), primary_key=True, nullable=False), sa.Column("data", sa.JSON(), primary_key=False, nullable=False), if_not_exists=True)
    op.create_table("users", sa.Column("id", sa.String(), primary_key=True, nullable=False), sa.Column("data", sa.JSON(), primary_key=False, nullable=False), if_not_exists=True)

def downgrade():
    op.drop_table("users")
    op.drop_table("restaurants")
    op.drop_table("orders")
    op.drop_table("dishes")
    op.drop_table("confirmations")
    op.drop_table("accounts")
