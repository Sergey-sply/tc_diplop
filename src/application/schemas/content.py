from datetime import datetime

from pydantic import BaseModel


class ArticleCreate(BaseModel):
    title: str
    summary: str | None = None
    content: str
    is_published: bool = False


class ArticleUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    content: str | None = None
    is_published: bool | None = None


class ArticleRead(BaseModel):
    id: int
    title: str
    summary: str | None = None
    content: str
    is_published: bool
    published_at: datetime | None = None
    created: datetime
    updated: datetime | None = None


class NotificationRead(BaseModel):
    id: int
    title: str
    message: str
    kind: str
    payload: dict | None = None
    is_read: bool
    read_at: datetime | None = None
    created: datetime


class NotificationCounters(BaseModel):
    total: int
    unread: int
