"""Create GramaSethu schema."""
from alembic import op
from sqlalchemy import inspect
from backend.app.database.session import Base
from backend.app.models import entities
revision="0001_initial"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    # Build the original pre-evidence schema. The following revision adds the
    # evidence metadata, so a fresh install exercises the same migration path
    # as an existing database upgrade.
    bind=op.get_bind()
    Base.metadata.create_all(bind=bind)
    columns={c["name"] for c in inspect(bind).get_columns("resolution_evidence")}
    added={"storage_key","original_name","content_type","size_bytes","uploader_id","activity"}
    if columns & added:
        foreign_keys={fk.get("name") for fk in inspect(bind).get_foreign_keys("resolution_evidence")}
        with op.batch_alter_table("resolution_evidence") as batch:
            if "fk_evidence_uploader" in foreign_keys:
                batch.drop_constraint("fk_evidence_uploader",type_="foreignkey")
            for name in ("activity","uploader_id","size_bytes","content_type","original_name","storage_key"):
                if name in columns: batch.drop_column(name)
def downgrade(): Base.metadata.drop_all(bind=op.get_bind())
