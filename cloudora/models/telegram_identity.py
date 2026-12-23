from datetime import datetime, timezone
from uuid import uuid4

from cloudora.extensions import db


class TelegramIdentity(db.Model):
    __tablename__ = "telegram_identities"
    __table_args__ = (db.UniqueConstraint("telegram_user_id", name="uq_telegram_identity_user"),)

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    telegram_user_id = db.Column(db.String(32), nullable=False)
    username = db.Column(db.String(64))
    verified_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
