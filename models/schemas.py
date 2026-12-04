from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Literal, Optional
from datetime import datetime, timezone
import uuid

ArticleStatus = Literal["BORRADOR", "PUBLICADO"]


class CertificateItem(BaseModel):
    title: str = Field(..., min_length=1)
    issuer: str = Field(..., min_length=1)
    year: str = Field(..., min_length=1)
    url: Optional[str] = None


class Profile(BaseModel):
    profile_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    full_name: str = Field(...)
    value_proposition: str = Field(...)
    bio: str = Field(...)
    avatar_url: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    certificates: List[CertificateItem] = Field(default_factory=list)
    social_links: Optional[dict] = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("skills", "certificates", mode="before")
    @classmethod
    def _default_empty_list(cls, value):
        return [] if value is None else value


class ProjectIn(BaseModel):
    title: str = Field(...)
    description: str = Field(...)
    image_url: Optional[str] = None
    repo_url: Optional[str] = None
    demo_url: Optional[str] = None
    tech_stack: List[str] = Field(..., min_length=1)


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    repo_url: Optional[str] = None
    demo_url: Optional[str] = None
    tech_stack: Optional[List[str]] = Field(None, min_length=1)


class ProjectOut(ProjectIn):
    project_id: str
    created_at: datetime


class MessageIn(BaseModel):
    sender_name: str = Field(...)
    sender_email: EmailStr = Field(...)
    subject: str = Field(...)
    content: str = Field(...)


class MessageOut(BaseModel):
    message_id: str
    status: str
    received_at: datetime


class ArticleIn(BaseModel):
    title: str = Field(...)
    slug: str = Field(...)
    content: str = Field(..., min_length=1)
    status: ArticleStatus = "BORRADOR"


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    content: Optional[str] = Field(None, min_length=1)
    status: Optional[ArticleStatus] = None


class ArticleOut(ArticleIn):
    article_id: str
    status: str
    created_at: datetime
    published_at: Optional[datetime] = None


class ProfileUpdate(BaseModel):
    full_name: str = Field(...)
    value_proposition: str = Field(...)
    bio: str = Field(...)
    avatar_url: Optional[str] = None
    skills: Optional[List[str]] = None
    certificates: Optional[List[CertificateItem]] = None
    social_links: Optional[dict] = None


class MessageDetailOut(MessageIn):
    message_id: str
    status: str
    received_at: datetime


class CommentIn(BaseModel):
    author_name: str = Field(..., min_length=1, max_length=100)
    content: str = Field(..., min_length=1, max_length=2000)


class CommentOut(BaseModel):
    comment_id: str
    article_id: str
    author_name: str
    content: str
    created_at: datetime


class LoginIn(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    expires_at: datetime
    username: str
