from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from keyboards.inline import categories_kb, products_kb, product_detail_kb
from models.category import Category
from models.product import Product
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from aiogram.types import FSInputFile


router = Router()

@router.callback_query(F.data == "catalog")
async def show_categories(callback: CallbackQuery, session):
    categories = await session.scalars(select(Category))
    await callback.message.edit_text("📂 Выберите категорию:", reply_markup=categories_kb(categories))

@router.callback_query(F.data.startswith("category_"))
async def show_products(callback: CallbackQuery, session):
    category_id = int(callback.data.split("_")[1])
    products = await session.scalars(select(Product).where(Product.category_id == category_id))
    await callback.message.edit_text(
        f"📦 Товары в категории:",
        reply_markup=products_kb(products, category_id)
    )

# bot/handlers/user/catalog.py — обновлённый show_product_detail

@router.callback_query(F.data.startswith("product_"))
async def show_product_detail(callback: CallbackQuery, session: AsyncSession):
    product_id = int(callback.data.split("_")[1])
    product = await session.get(Product, product_id)
    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return

    text = f"<b>{product.name}</b>\n\n{product.description[:500]} ...\n\n💰 <b>{product.price} руб.</b>"

    # Проверяем, есть ли фото
    if product.photo_url:
        # Отправляем фото с caption
        await callback.message.delete()  # удаляем предыдущее сообщение
        await callback.message.answer_photo(
            photo=FSInputFile(product.photo_url),
            caption=text,
            reply_markup=product_detail_kb(product_id, in_cart=False),  # TODO: проверить in_cart
            parse_mode="HTML"
        )
    else:
        # Отправляем только текст
        await callback.message.edit_text(
            text,
            reply_markup=product_detail_kb(product_id, in_cart=False),
            parse_mode="HTML"
        )