import hashlib
from datetime import datetime, timezone

from cloudora.extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TelegramChannelChallenge(db.Model):
    __tablename__ = "telegram_channel_challenges"

    id = db.Column(db.String(64), primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    code_hash = db.Column(db.String(64), nullable=False, unique=True)
    poll_secret_hash = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="pending", index=True)
    telegram_channel_id = db.Column(db.String(32))
    channel_title = db.Column(db.String(255))
    expires_at = db.Column(db.DateTime(timezone=False), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=False), nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime(timezone=False))

    @staticmethod
    def hash_value(value):
        return hashlib.sha256(value.encode("utf-8")).hexdigest()
