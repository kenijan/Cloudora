from datetime import datetime, timezone
from uuid import uuid4

from cloudora.extensions import db


class TransferJob(db.Model):
    __tablename__ = "transfer_jobs"
    __table_args__ = (db.Index("ix_transfer_jobs_user_status", "user_id", "status"),)

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    file_id = db.Column(db.String(36), db.ForeignKey("files.id", ondelete="SET NULL"))
    direction = db.Column(db.String(16), nullable=False)
    status = db.Column(db.String(24), nullable=False, default="waiting")
    bytes_total = db.Column(db.BigInteger, nullable=False, default=0)
    bytes_transferred = db.Column(db.BigInteger, nullable=False, default=0)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    last_error_code = db.Column(db.String(64))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
