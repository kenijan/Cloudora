from datetime import datetime, timezone
from uuid import uuid4

from cloudora.extensions import db


class StorageConnection(db.Model):
    __tablename__ = "storage_connections"
    __table_args__ = (
        db.UniqueConstraint("user_id", name="uq_storage_connection_user"),
        db.UniqueConstraint("telegram_channel_id", name="uq_storage_connection_channel"),
    )

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    telegram_channel_id = db.Column(db.String(32))
    channel_title = db.Column(db.String(255))
    bot_is_admin = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(24), nullable=False, default="pending")
    verified_at = db.Column(db.DateTime(timezone=True))
    last_synced_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
