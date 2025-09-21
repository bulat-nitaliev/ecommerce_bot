# database/session.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from config import settings

# Создаём асинхронный движок
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,  # можно True для дебага
    future=True,
)

# Создаём фабрику сессий
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

# Утилита для получения сессии (можно использовать в Depends или middleware)
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session