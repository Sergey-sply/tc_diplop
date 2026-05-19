
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from src.infrastructure.core.settings import settings
from src.infrastructure.database.models import Base

async_engine = create_async_engine(
    settings.DATABASE_URL_asyncpg,
    echo=False,
    future=True,
)
async_session_maker: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False
)

async def check_db_connection():
    try:
        async with async_engine.connect() as conn:
            r = await conn.execute("SELECT 1")
            print(r)
    except Exception as e:
        raise RuntimeError(f"Database connection failed: {e}")

async def create_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)