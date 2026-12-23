from datetime import datetime, timezone
from uuid import uuid4

from cloudora.extensions import db


class VirtualFolder(db.Model):
    __tablename__ = "virtual_folders"
    __table_args__ = (db.UniqueConstraint("user_id", "parent_id", "name", name="uq_folder_sibling_name"),)

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = db.Column(db.String(36), db.ForeignKey("virtual_folders.id", ondelete="CASCADE"))
    name = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
