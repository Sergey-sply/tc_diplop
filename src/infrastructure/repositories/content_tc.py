from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.repositories.content_tc import ContentRepositoryPort
from src.application.schemas.content import ArticleCreate, ArticleRead, ArticleUpdate, NotificationCounters, NotificationRead
from src.infrastructure.database.models import Article, SiteNotification


class ContentRepository(ContentRepositoryPort):
    def __init__(self, session: AsyncSession):
        self._session = session

    @staticmethod
    def _article_to_read(obj: Article) -> ArticleRead:
        return ArticleRead(
            id=obj.id,
            title=obj.title,
            summary=obj.summary,
            content=obj.content,
            is_published=obj.is_published,
            published_at=obj.published_at,
            created=obj.created,
            updated=obj.updated,
        )

    @staticmethod
    def _notification_to_read(obj: SiteNotification) -> NotificationRead:
        return NotificationRead(
            id=obj.id,
            title=obj.title,
            message=obj.message,
            kind=obj.kind,
            payload=obj.payload,
            is_read=obj.is_read,
            read_at=obj.read_at,
            created=obj.created,
        )

    async def list_articles(self, published_only: bool = True) -> list[ArticleRead]:
        stmt = select(Article).order_by(Article.published_at.desc().nullslast(), Article.created.desc())
        if published_only:
            stmt = stmt.where(Article.is_published.is_(True))
        result = await self._session.execute(stmt)
        return [self._article_to_read(item) for item in result.scalars().all()]

    async def get_article(self, article_id: int, published_only: bool = True) -> ArticleRead | None:
        stmt = select(Article).where(Article.id == article_id)
        if published_only:
            stmt = stmt.where(Article.is_published.is_(True))
        obj = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._article_to_read(obj) if obj else None

    async def create_article(self, data: ArticleCreate) -> ArticleRead:
        published_at = datetime.now(timezone.utc) if data.is_published else None
        obj = Article(**data.model_dump(), published_at=published_at)
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return self._article_to_read(obj)

    async def update_article(self, article_id: int, data: ArticleUpdate) -> ArticleRead | None:
        obj = await self._session.get(Article, article_id)
        if obj is None:
            return None
        payload = data.model_dump(exclude_unset=True)
        if 'is_published' in payload and payload['is_published'] and not obj.is_published:
            payload['published_at'] = datetime.now(timezone.utc)
        for key, value in payload.items():
            setattr(obj, key, value)
        await self._session.flush()
        await self._session.refresh(obj)
        return self._article_to_read(obj)

    async def list_notifications(self, user_id: int, unread_only: bool = False) -> list[NotificationRead]:
        stmt = select(SiteNotification).where(SiteNotification.user_id == user_id).order_by(SiteNotification.created.desc())
        if unread_only:
            stmt = stmt.where(SiteNotification.is_read.is_(False))
        result = await self._session.execute(stmt)
        return [self._notification_to_read(item) for item in result.scalars().all()]

    async def get_notification_counters(self, user_id: int) -> NotificationCounters:
        total_stmt = select(func.count(SiteNotification.id)).where(SiteNotification.user_id == user_id)
        unread_stmt = select(func.count(SiteNotification.id)).where(SiteNotification.user_id == user_id, SiteNotification.is_read.is_(False))
        total = int((await self._session.execute(total_stmt)).scalar() or 0)
        unread = int((await self._session.execute(unread_stmt)).scalar() or 0)
        return NotificationCounters(total=total, unread=unread)

    async def create_notification(self, user_id: int, title: str, message: str, kind: str = "info", payload: dict | None = None) -> NotificationRead:
        obj = SiteNotification(user_id=user_id, title=title, message=message, kind=kind, payload=payload)
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return self._notification_to_read(obj)

    async def mark_notification_read(self, user_id: int, notification_id: int) -> bool:
        obj = await self._session.get(SiteNotification, notification_id)
        if obj is None or obj.user_id != user_id:
            return False
        if not obj.is_read:
            obj.is_read = True
            obj.read_at = datetime.now(timezone.utc)
            await self._session.flush()
        return True

    async def mark_all_notifications_read(self, user_id: int) -> int:
        stmt = update(SiteNotification).where(SiteNotification.user_id == user_id, SiteNotification.is_read.is_(False)).values(is_read=True, read_at=datetime.now(timezone.utc))
        result = await self._session.execute(stmt)
        return result.rowcount or 0
