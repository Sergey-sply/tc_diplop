from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from src.api.security.auth import get_token_payload
from src.api.security.role_filter import get_current_admin
from src.application.ports.services.content_tc import ContentServicePort
from src.application.schemas.content import ArticleCreate, ArticleRead, ArticleUpdate, NotificationCounters, NotificationRead
from src.application.schemas.user import UserBaseSchema
from src.application.usecases.training_center import CreateArticleUseCase, MarkAllNotificationsReadUseCase, MarkNotificationReadUseCase, UpdateArticleUseCase


public_content_router = APIRouter(tags=["content"], route_class=DishkaRoute)
notifications_router = APIRouter(prefix="/notifications", tags=["notifications"], route_class=DishkaRoute)
admin_content_router = APIRouter(prefix="/admin/articles", tags=["admin-content"], route_class=DishkaRoute)


@public_content_router.get("/articles", response_model=list[ArticleRead])
async def list_articles(content_service: FromDishka[ContentServicePort]):
    return await content_service.list_articles(published_only=True)


@public_content_router.get("/articles/{article_id}", response_model=ArticleRead)
async def get_article(article_id: int, content_service: FromDishka[ContentServicePort]):
    article = await content_service.get_article(article_id, published_only=True)
    if article is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article


@notifications_router.get("", response_model=list[NotificationRead])
async def list_notifications(
    content_service: FromDishka[ContentServicePort],
    unread_only: bool = False,
    user: UserBaseSchema = Depends(get_token_payload),
):
    return await content_service.list_notifications(user.id, unread_only=unread_only)


@notifications_router.get("/counters", response_model=NotificationCounters)
async def notification_counters(
    content_service: FromDishka[ContentServicePort],
    user: UserBaseSchema = Depends(get_token_payload),
):
    return await content_service.get_notification_counters(user.id)


@notifications_router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def mark_notification_read(
    notification_id: int,
    usecase: FromDishka[MarkNotificationReadUseCase],
    user: UserBaseSchema = Depends(get_token_payload),
):
    updated = await usecase(user.id, notification_id)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")


@notifications_router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_notifications_read(
    usecase: FromDishka[MarkAllNotificationsReadUseCase],
    user: UserBaseSchema = Depends(get_token_payload),
):
    await usecase(user.id)


@admin_content_router.get("", response_model=list[ArticleRead])
async def admin_list_articles(content_service: FromDishka[ContentServicePort], _: UserBaseSchema = Depends(get_current_admin)):
    return await content_service.list_articles(published_only=False)


@admin_content_router.post("", response_model=ArticleRead)
async def create_article(payload: ArticleCreate, usecase: FromDishka[CreateArticleUseCase], _: UserBaseSchema = Depends(get_current_admin)):
    return await usecase(payload)


@admin_content_router.patch("/{article_id}", response_model=ArticleRead)
async def update_article(article_id: int, payload: ArticleUpdate, usecase: FromDishka[UpdateArticleUseCase], _: UserBaseSchema = Depends(get_current_admin)):
    article = await usecase(article_id, payload)
    if article is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article
