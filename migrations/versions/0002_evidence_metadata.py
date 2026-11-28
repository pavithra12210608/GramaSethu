"""Add safe evidence metadata."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_evidence_metadata"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    existing={c["name"] for c in inspect(op.get_bind()).get_columns("resolution_evidence")}
    additions=[("storage_key",sa.String(255),True),("original_name",sa.String(255),True),("content_type",sa.String(120),True),("size_bytes",sa.Integer(),True),("uploader_id",sa.Integer(),True),("activity",sa.String(40),False)]
    for name,typ,nullable in additions:
        if name not in existing:
            op.add_column("resolution_evidence",sa.Column(name,typ,nullable=nullable,server_default="resolution" if name=="activity" else None))
    fks={fk.get("name") for fk in inspect(op.get_bind()).get_foreign_keys("resolution_evidence")}
    if "fk_evidence_uploader" not in fks:
        with op.batch_alter_table("resolution_evidence") as batch:
            batch.create_foreign_key("fk_evidence_uploader", "users", ["uploader_id"], ["id"])

def downgrade():
    existing={c["name"] for c in inspect(op.get_bind()).get_columns("resolution_evidence")}
    if "fk_evidence_uploader" in {fk.get("name") for fk in inspect(op.get_bind()).get_foreign_keys("resolution_evidence")}:
        with op.batch_alter_table("resolution_evidence") as batch: batch.drop_constraint("fk_evidence_uploader",type_="foreignkey")
    for name in ("activity","uploader_id","size_bytes","content_type","original_name","storage_key"):
        if name in existing: op.drop_column("resolution_evidence",name)
