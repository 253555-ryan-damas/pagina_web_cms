from sqlalchemy import Column, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid
from database import Base


class ProfileDB(Base):
    __tablename__ = "profiles"

    profile_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = Column(String, nullable=False)
    value_proposition = Column(String, nullable=False)
    bio = Column(Text, nullable=False)
    avatar_url = Column(Text, nullable=True)
    skills = Column(JSON, nullable=True, default=list)
    certificates = Column(JSON, nullable=True, default=list)
    social_links = Column(JSON, nullable=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ProjectDB(Base):
    __tablename__ = "projects"

    project_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    image_url = Column(String, nullable=True)
    repo_url = Column(String, nullable=True)
    demo_url = Column(String, nullable=True)
    tech_stack = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class MessageDB(Base):
    __tablename__ = "messages"

    message_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_name = Column(String, nullable=False)
    sender_email = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String, default="NO_LEIDO")
    received_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ArticleDB(Base):
    __tablename__ = "articles"

    article_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String, default="BORRADOR")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    published_at = Column(DateTime, nullable=True)

    comments = relationship(
        "CommentDB",
        back_populates="article",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CommentDB(Base):
    __tablename__ = "comments"

    comment_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(
        String,
        ForeignKey("articles.article_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_name = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    article = relationship("ArticleDB", back_populates="comments")
