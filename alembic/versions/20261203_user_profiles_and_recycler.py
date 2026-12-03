"""Add user profile/contact columns and recycler_id/contact_phone on pickup_requests.

Revision ID: 20261203_user_profiles_and_recycler
Revises: 20231104_collector_and_indexes
Create Date: 2026-12-03
"""

from alembic import op
import sqlalchemy as sa

revision = "20261203_user_profiles_and_recycler"
down_revision = "20231104_collector_and_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("full_name", sa.String(150), nullable=True))
        batch_op.add_column(sa.Column("phone_number", sa.String(20), nullable=True))
        batch_op.add_column(sa.Column("address", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("city", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("vehicle_info", sa.String(150), nullable=True))
        batch_op.add_column(sa.Column("employee_or_license_number", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("institute_name", sa.String(200), nullable=True))
        batch_op.add_column(sa.Column("registration_number", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("institute_address", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("contact_phone", sa.String(20), nullable=True))
        batch_op.add_column(sa.Column("accreditation_or_license_details", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("description", sa.Text(), nullable=True))
        batch_op.create_index("ix_users_registration_number", ["registration_number"], unique=True)

    with op.batch_alter_table("pickup_requests") as batch_op:
        batch_op.add_column(
            sa.Column(
                "recycler_id",
                sa.Integer(),
                sa.ForeignKey("recyclers.id", name="fk_pickup_requests_recycler_id"),
                nullable=True,
            )
        )
        batch_op.add_column(sa.Column("contact_phone", sa.String(20), nullable=True))
        batch_op.create_index("ix_pickup_requests_recycler_id", ["recycler_id"])


def downgrade() -> None:
    with op.batch_alter_table("pickup_requests") as batch_op:
        batch_op.drop_index("ix_pickup_requests_recycler_id")
        batch_op.drop_column("contact_phone")
        batch_op.drop_column("recycler_id")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_registration_number")
        batch_op.drop_column("description")
        batch_op.drop_column("accreditation_or_license_details")
        batch_op.drop_column("contact_phone")
        batch_op.drop_column("institute_address")
        batch_op.drop_column("registration_number")
        batch_op.drop_column("institute_name")
        batch_op.drop_column("employee_or_license_number")
        batch_op.drop_column("vehicle_info")
        batch_op.drop_column("city")
        batch_op.drop_column("address")
        batch_op.drop_column("phone_number")
        batch_op.drop_column("full_name")
