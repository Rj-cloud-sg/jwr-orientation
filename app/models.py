from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Learner(Base):
    __tablename__ = "learners"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_number: Mapped[str] = mapped_column(String(32), unique=True)
    access_code_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ContentSnapshot(Base):
    """One saved version of a scenario, keyed by a hash of its content."""

    __tablename__ = "content_snapshots"

    content_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String(64), index=True)
    content: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True)
    scenario_id: Mapped[str] = mapped_column(String(64))
    correct: Mapped[int]
    total: Mapped[int]
    pass_threshold_used: Mapped[float] = mapped_column(Float)
    answers: Mapped[dict | None] = mapped_column(JSON)
    # Which version of the quiz this attempt was graded against (NULL for attempts saved before versioning).
    content_hash: Mapped[str | None] = mapped_column(
        ForeignKey("content_snapshots.content_hash", name="fk_attempts_content_hash"), index=True
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

class HrUser(Base):
    __tablename__ = "hr_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ItemProgress(Base):
    """What we remember about a learner and one module item that attempts cannot tell us.

    Lessons and videos: completed_at. Quizzes: only a draft of the unsaved answers,
    because "passed" is always worked out from the attempts.
    """

    __tablename__ = "item_progress"

    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), primary_key=True)
    module_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    item_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario_id: Mapped[str | None] = mapped_column(String(64), index=True)  # set for quiz drafts
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    draft: Mapped[dict | None] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class SignoffEvent(Base):
    """One step in a learner's orientation sign-off. Rows are only ever added, never changed.

    kind is "acknowledged" (the learner), or "approved" / "coaching_requested" (an HR user).
    The learner's current state is worked out from the newest event for that learner.
    """

    __tablename__ = "signoff_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True)
    kind: Mapped[str] = mapped_column(String(24))
    hr_user_id: Mapped[int | None] = mapped_column(ForeignKey("hr_users.id"))  # who reviewed; NULL for the learner's own step
    comment: Mapped[str | None] = mapped_column(String(400))  # what to practice; set when coaching is requested
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SafetyFlag(Base):
    """An unsafe answer that an HR user must review before approving the learner.

    The description is copied from the quiz when the flag is raised, so editing the quiz later
    does not change what an old flag says. Passing a later try does not clear a flag.
    """

    __tablename__ = "safety_flags"

    id: Mapped[int] = mapped_column(primary_key=True)
    learner_id: Mapped[int] = mapped_column(ForeignKey("learners.id"), index=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id"))
    question_id: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(String(400))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("hr_users.id"))  # NULL until reviewed
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
