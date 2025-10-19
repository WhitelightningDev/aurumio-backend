"""initial schema

Revision ID: 0001
Revises: 
Create Date: 2025-10-19 00:00:00.000000

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("role", sa.String(length=16), nullable=False, index=True),
        sa.Column("account_name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("cell_number", sa.String(length=32), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
        sa.Column("notify_whatsapp", sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column("notify_sms", sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
        sa.Column("notify_email", sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column("is_superuser", sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
        sa.Column("kyc_verified", sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "products",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False, unique=True, index=True),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "market_prices",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("product_id", sa.String(length=36), sa.ForeignKey("products.id", ondelete="CASCADE"), index=True),
        sa.Column("price_zar", sa.Numeric(18, 2), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "fee_schedules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("product_id", sa.String(length=36), sa.ForeignKey("products.id", ondelete="CASCADE"), index=True),
        sa.Column("buyer_fixed", sa.Numeric(18, 2), nullable=False, server_default="0"),
        sa.Column("buyer_percent", sa.Numeric(6, 4), nullable=False, server_default="0"),
        sa.Column("seller_fixed", sa.Numeric(18, 2), nullable=False, server_default="0"),
        sa.Column("seller_percent", sa.Numeric(6, 4), nullable=False, server_default="0"),
        sa.Column("active_from", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "admin_bank_accounts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("bank_name", sa.String(length=128), nullable=False),
        sa.Column("account_name", sa.String(length=255), nullable=False),
        sa.Column("account_number", sa.String(length=64), nullable=False),
        sa.Column("branch_code", sa.String(length=32), nullable=False),
        sa.Column("reference_hint", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.sql.expression.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "offers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True),
        sa.Column("product_id", sa.String(length=36), sa.ForeignKey("products.id", ondelete="CASCADE"), index=True),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("qty_total", sa.Numeric(18, 3), nullable=False),
        sa.Column("qty_remaining", sa.Numeric(18, 3), nullable=False),
        sa.Column("price_per_unit_gross", sa.Numeric(18, 2), nullable=False),
        sa.Column("seller_net_per_unit", sa.Numeric(18, 2), nullable=False),
        sa.Column("buyer_net_to_seller_per_unit", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_offers_product_side_price", "offers", ["product_id", "side", sa.text("price_per_unit_gross DESC")])

    op.create_table(
        "pending_transactions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("buyer_offer_id", sa.String(length=36), sa.ForeignKey("offers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("seller_offer_id", sa.String(length=36), sa.ForeignKey("offers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("product_id", sa.String(length=36), sa.ForeignKey("products.id", ondelete="CASCADE"), index=True),
        sa.Column("qty", sa.Numeric(18, 3), nullable=False),
        sa.Column("price_per_unit_gross", sa.Numeric(18, 2), nullable=False),
        sa.Column("buyer_net_to_seller_per_unit", sa.Numeric(18, 2), nullable=False),
        sa.Column("fees_snapshot_json", sa.String(length=4096), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "files",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("owner_user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("path", sa.String(length=1024), nullable=False),
        sa.Column("mime", sa.String(length=128), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "payments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("pending_tx_id", sa.String(length=36), sa.ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("reference", sa.String(length=64), nullable=False),
        sa.Column("proof_file_id", sa.String(length=36), sa.ForeignKey("files.id", ondelete="SET NULL"), nullable=True),
        sa.Column("marked_paid_by", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "shipments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("pending_tx_id", sa.String(length=36), sa.ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True),
        sa.Column("method", sa.String(length=8), nullable=False),
        sa.Column("tracking_number", sa.String(length=64), nullable=False),
        sa.Column("waybill_file_id", sa.String(length=36), sa.ForeignKey("files.id", ondelete="SET NULL"), nullable=True),
        sa.Column("shipped_at", sa.DateTime(), nullable=True),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "payouts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("pending_tx_id", sa.String(length=36), sa.ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True),
        sa.Column("seller_user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("paid_at", sa.DateTime(), nullable=True),
        sa.Column("reference", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "user_addresses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True),
        sa.Column("label", sa.String(length=64), nullable=False),
        sa.Column("street", sa.String(length=255), nullable=False),
        sa.Column("city", sa.String(length=128), nullable=False),
        sa.Column("province", sa.String(length=64), nullable=False),
        sa.Column("postal_code", sa.String(length=16), nullable=False),
        sa.Column("country", sa.String(length=2), nullable=False, server_default="ZA"),
        sa.Column("pudo_locker_code", sa.String(length=32), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.sql.expression.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "user_bank_details",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True),
        sa.Column("bank_name", sa.String(length=128), nullable=False),
        sa.Column("account_name", sa.String(length=255), nullable=False),
        sa.Column("account_number", sa.String(length=64), nullable=False),
        sa.Column("branch_code", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("actor_user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("entity", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.String(length=4096), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "idempotency_keys",
        sa.Column("key", sa.String(length=128), primary_key=True),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("request_hash", sa.String(length=128), nullable=False),
        sa.Column("response_status_code", sa.Integer(), nullable=True),
        sa.Column("response_payload", sa.String(length=1_000_000), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("idempotency_keys")
    op.drop_table("audit_logs")
    op.drop_table("user_bank_details")
    op.drop_table("user_addresses")
    op.drop_table("payouts")
    op.drop_table("shipments")
    op.drop_table("payments")
    op.drop_table("files")
    op.drop_table("pending_transactions")
    op.drop_index("ix_offers_product_side_price", table_name="offers")
    op.drop_table("offers")
    op.drop_table("admin_bank_accounts")
    op.drop_table("fee_schedules")
    op.drop_table("market_prices")
    op.drop_table("products")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
