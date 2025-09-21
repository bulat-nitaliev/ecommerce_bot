import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import settings
from middlewares.db import DbSessionMiddleware
from database.engine import AsyncSessionLocal
from handlers.user.start import router as start_router
from handlers.user.catalog import router as catalog_router
from handlers.user.cart import router as cart_router
from handlers.user.checkout import router as checkout_router
from handlers.admin.products import router as admin_products_router
from handlers.admin.orders import router as admin_orders_router

async def main():
    logging.basicConfig(level=logging.INFO)

    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Подключаем middleware для сессий БД
    dp.update.middleware(DbSessionMiddleware(session_pool=AsyncSessionLocal))

    # Подключаем роутеры
    dp.include_router(start_router)
    dp.include_router(catalog_router)
    dp.include_router(cart_router)
    dp.include_router(checkout_router)
    dp.include_router(admin_products_router)
    dp.include_router(admin_orders_router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())