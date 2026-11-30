from datetime import datetime

from sqlalchemy import Integer, String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class InstagramMedia(Base):
    __tablename__ = "instagram_media"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    instagram_media_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    instagram_account_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )

    media_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    media_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    permalink: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    caption: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    timestamp: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )