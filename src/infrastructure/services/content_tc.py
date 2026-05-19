from src.application.ports.repositories.content_tc import ContentRepositoryPort
from src.application.ports.services.content_tc import ContentServicePort
from src.application.schemas.content import ArticleCreate, ArticleRead, ArticleUpdate, NotificationCounters, NotificationRead


class ContentService(ContentServicePort):
    def __init__(self, repo: ContentRepositoryPort):
        self.repo = repo

    async def list_articles(self, published_only: bool = True) -> list[ArticleRead]:
        return await self.repo.list_articles(published_only=published_only)

    async def get_article(self, article_id: int, published_only: bool = True) -> ArticleRead | None:
        return await self.repo.get_article(article_id, published_only=published_only)

    async def create_article(self, data: ArticleCreate) -> ArticleRead:
        return await self.repo.create_article(data)

    async def update_article(self, article_id: int, data: ArticleUpdate) -> ArticleRead | None:
        return await self.repo.update_article(article_id, data)

    async def list_notifications(self, user_id: int, unread_only: bool = False) -> list[NotificationRead]:
        return await self.repo.list_notifications(user_id, unread_only=unread_only)

    async def get_notification_counters(self, user_id: int) -> NotificationCounters:
        return await self.repo.get_notification_counters(user_id)

    async def create_notification(self, user_id: int, title: str, message: str, kind: str = "info", payload: dict | None = None) -> NotificationRead:
        return await self.repo.create_notification(user_id, title, message, kind=kind, payload=payload)

    async def mark_notification_read(self, user_id: int, notification_id: int) -> bool:
        return await self.repo.mark_notification_read(user_id, notification_id)

    async def mark_all_notifications_read(self, user_id: int) -> int:
        return await self.repo.mark_all_notifications_read(user_id)
