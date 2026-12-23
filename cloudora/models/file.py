from datetime import datetime, timezone
from uuid import uuid4

from cloudora.extensions import db


class StoredFile(db.Model):
    __tablename__ = "files"
    __table_args__ = (db.Index("ix_files_user_name", "user_id", "original_name"), db.Index("ix_files_user_hash", "user_id", "sha256"))

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    folder_id = db.Column(db.String(36), db.ForeignKey("virtual_folders.id", ondelete="SET NULL"), index=True)
    original_name = db.Column(db.String(512), nullable=False)
    mime_type = db.Column(db.String(255))
    category = db.Column(db.String(32), nullable=False, default="other")
    size_bytes = db.Column(db.BigInteger, nullable=False)
    sha256 = db.Column(db.String(64))
    telegram_channel_id = db.Column(db.String(32))
    telegram_message_id = db.Column(db.String(32))
    telegram_file_id = db.Column(db.Text)
    status = db.Column(db.String(24), nullable=False, default="pending")
    deleted_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
