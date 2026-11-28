"""Allow the full opaque public complaint identifier."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, text

revision = "0003_public_id_capacity"
down_revision = "0002_evidence_metadata"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("complaints") as batch:
        batch.alter_column("public_id", existing_type=sa.String(20), type_=sa.String(40), existing_nullable=False)

def downgrade():
    bind=op.get_bind()
    too_long=bind.execute(text("SELECT count(*) FROM complaints WHERE length(public_id) > 20")).scalar_one()
    if too_long:
        raise RuntimeError("Cannot downgrade complaint ID width: rows contain IDs longer than 20 characters; preserve them by remaining at revision 0003_public_id_capacity.")
    with op.batch_alter_table("complaints") as batch:
        batch.alter_column("public_id", existing_type=sa.String(40), type_=sa.String(20), existing_nullable=False)
