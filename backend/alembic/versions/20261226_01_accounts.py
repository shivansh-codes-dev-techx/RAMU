"""Add farmer accounts, authenticated sessions, farms, crops and ownership."""
from alembic import op
import sqlalchemy as sa

revision = "20261226_01"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("farmer_accounts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("mobile_number_normalized", sa.String(20), nullable=False), sa.Column("pin_hash", sa.String(255), nullable=False), sa.Column("recovery_code_hash", sa.String(255), nullable=False), sa.Column("state", sa.String(80)), sa.Column("district", sa.String(80)), sa.Column("block_tehsil", sa.String(120)), sa.Column("village", sa.String(120)), sa.Column("preferred_language", sa.String(20), nullable=False), sa.Column("onboarding_status", sa.String(30), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False), sa.Column("failed_login_count", sa.Integer(), nullable=False), sa.Column("locked_until", sa.DateTime()), sa.Column("last_login_at", sa.DateTime()), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False), sa.UniqueConstraint("mobile_number_normalized"))
    op.create_table("auth_sessions", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("account_id", sa.Integer(), sa.ForeignKey("farmer_accounts.id", ondelete="CASCADE"), nullable=False), sa.Column("token_hash", sa.String(64), nullable=False), sa.Column("csrf_token_hash", sa.String(64), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("last_used_at", sa.DateTime(), nullable=False), sa.Column("expires_at", sa.DateTime(), nullable=False), sa.Column("revoked_at", sa.DateTime()), sa.UniqueConstraint("token_hash"))
    op.create_index("ix_auth_sessions_account_id", "auth_sessions", ["account_id"])
    op.create_index("ix_auth_sessions_active", "auth_sessions", ["account_id", "revoked_at"])
    op.create_table("farm_plots", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("account_id", sa.Integer(), sa.ForeignKey("farmer_accounts.id", ondelete="CASCADE"), nullable=False), sa.Column("plot_name", sa.String(120)), sa.Column("area", sa.Float(), nullable=False), sa.Column("area_unit", sa.String(20), nullable=False), sa.Column("soil_type", sa.String(80)), sa.Column("irrigation_type", sa.String(80)), sa.Column("water_source", sa.String(120)), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_farm_plots_account_id", "farm_plots", ["account_id"])
    op.create_table("farm_crops", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("plot_id", sa.Integer(), sa.ForeignKey("farm_plots.id", ondelete="CASCADE"), nullable=False), sa.Column("crop_name", sa.String(120), nullable=False), sa.Column("cultivated_area", sa.Float()), sa.Column("area_unit", sa.String(20)), sa.Column("sowing_date", sa.String(20)), sa.Column("current_stage", sa.String(120)), sa.Column("season", sa.String(80)), sa.Column("next_crop_plan", sa.String(120)), sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_farm_crops_plot_id", "farm_crops", ["plot_id"])
    with op.batch_alter_table("chat_sessions") as batch: batch.add_column(sa.Column("account_id", sa.Integer(), sa.ForeignKey("farmer_accounts.id", ondelete="SET NULL"), nullable=True))
    with op.batch_alter_table("farmer_profiles") as batch: batch.add_column(sa.Column("account_id", sa.Integer(), sa.ForeignKey("farmer_accounts.id", ondelete="SET NULL"), nullable=True))
    op.create_index("ix_chat_sessions_account_id", "chat_sessions", ["account_id"])
    op.create_index("ix_farmer_profiles_account_id", "farmer_profiles", ["account_id"])

def downgrade():
    op.drop_index("ix_farmer_profiles_account_id", table_name="farmer_profiles")
    op.drop_index("ix_chat_sessions_account_id", table_name="chat_sessions")
    with op.batch_alter_table("farmer_profiles") as batch: batch.drop_column("account_id")
    with op.batch_alter_table("chat_sessions") as batch: batch.drop_column("account_id")
    op.drop_table("farm_crops"); op.drop_table("farm_plots")
    op.drop_index("ix_auth_sessions_active", table_name="auth_sessions"); op.drop_index("ix_auth_sessions_account_id", table_name="auth_sessions"); op.drop_table("auth_sessions")
    op.drop_table("farmer_accounts")
