from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import String, ForeignKey
from .base import Base, TimeStamp
import uuid
import enum


class ActivityType(str, enum.Enum):
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"


class ModelType(str, enum.Enum):
    ORGANIZATIONS = "organizations"
    ORGANIZATION_MEMBERS = "organization_members"
    USERS = "users"
    TEAMS = "teams"
    TEAMMEMBERS = "teammembers"
    PROJECTS = "projects"
    TASKS = "tasks"
    LABELS = "labels"
    TASKLABELS = "tasklabels"
    MILESTONES = "milestones"


class Activity(Base, TimeStamp):
    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    action: Mapped[ActivityType] = mapped_column(
        String, default="created", nullable=False
    )
    model_type: Mapped[ModelType] = mapped_column(
        String, default="organization", nullable=False
    )
    model_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Name or title of the record at the time of the event, so the feed can
    # still say what happened after the record is deleted.
    model_name: Mapped[str | None] = mapped_column(String, nullable=True)
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE")
    )
