"""SQLAlchemy database models for AI TrustCheck."""

import json
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(db.Model):
    """Registered application user."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    analyses = db.relationship(
        "AnalysisHistory",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    checklist_progress = db.relationship(
        "ChecklistProgress",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    learning_progress = db.relationship(
        "LearningProgress",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )


class AnalysisHistory(db.Model):
    """Saved AI response evaluation belonging to a specific user."""

    __tablename__ = "analysis_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_prompt = db.Column(db.Text, nullable=True)
    ai_response = db.Column(db.Text, nullable=False)
    analysis_result = db.Column(db.Text, nullable=False)
    overall_assessment = db.Column(db.String(64), nullable=False, default="Needs verification")
    issues_count = db.Column(db.Integer, nullable=False, default=0)
    analysis_mode = db.Column(db.String(32), nullable=False, default="demo")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    user = db.relationship("User", back_populates="analyses")

    def parsed_result(self) -> dict:
        """Safely decode stored JSON analysis results."""
        try:
            data = json.loads(self.analysis_result)
            return data if isinstance(data, dict) else {}
        except (TypeError, ValueError):
            return {}


class ChecklistProgress(db.Model):
    """Per-user saved AI verification checklist progress."""

    __tablename__ = "checklist_progress"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    completed_items = db.Column(db.Text, nullable=False, default="[]")
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user = db.relationship("User", back_populates="checklist_progress")

    def get_items(self) -> list[str]:
        """Return validated list of completed checklist item IDs."""
        try:
            items = json.loads(self.completed_items)
            if isinstance(items, list):
                return [str(item) for item in items]
        except (TypeError, ValueError):
            pass
        return []

    def set_items(self, items: list[str]) -> None:
        """Serialize checklist item IDs as JSON."""
        self.completed_items = json.dumps(items)


class LearningProgress(db.Model):
    """Tracks educational module and quiz completion for a user."""

    __tablename__ = "learning_progress"
    __table_args__ = (
        db.UniqueConstraint("user_id", "module_key", name="uq_user_module"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    module_key = db.Column(db.String(64), nullable=False)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    score = db.Column(db.Integer, nullable=True)
    total = db.Column(db.Integer, nullable=True)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user = db.relationship("User", back_populates="learning_progress")
