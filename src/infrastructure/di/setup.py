from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from src.infrastructure.di.providers import ServicesProvider, RepositoriesProvider, \
    UseCasesProvider, SQLAlchemyProvider, SettingsProvider


def ioc_factory() -> AsyncContainer:
    container = make_async_container(
        SQLAlchemyProvider(),
        ServicesProvider(),
        RepositoriesProvider(),
        UseCasesProvider(),
        SettingsProvider()
    )
    return container

def init_di(app: FastAPI) -> None:
    container = ioc_factory()
    setup_dishka(container, app=app)
