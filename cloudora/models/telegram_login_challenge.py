from datetime import datetime, timezone

from cloudora.extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TelegramLoginChallenge(db.Model):
    __tablename__ = "telegram_login_challenges"

    id = db.Column(db.String(64), primary_key=True)
    poll_secret_hash = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(16), nullable=False, default="pending", index=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at = db.Column(db.DateTime(timezone=False), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=False), nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime(timezone=False))
