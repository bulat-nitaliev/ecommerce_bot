# bot/handlers/user/cart.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from models.user import User
from models.product import Product
from models.cart import CartItem
from utils.states import CartEditStates
from aiogram.filters import Command
from aiogram.types import Message
from keyboards.inline import (
    cart_kb, product_detail_kb, categories_kb,
    delivery_kb, confirm_order_kb, products_kb
)
from config import settings

router = Router()

# Добавление в корзину
@router.callback_query(F.data.startswith("add_to_cart_"))
async def add_to_cart(callback: CallbackQuery, session: AsyncSession):
    product_id = int(callback.data.split("_")[3])
    user_tg_id = callback.from_user.id

    user = (await session.scalars(select(User).where(User.telegram_id == user_tg_id))).first()
    if not user:
        await callback.answer("❌ Пользователь не найден. Начните с /start", show_alert=True)
        return

    # Проверяем, есть ли уже такой товар в корзине
    cart_item = (await session.scalars(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )).first()

    if cart_item:
        cart_item.quantity += 1
    else:
        cart_item = CartItem(user_id=user.id, product_id=product_id, quantity=1)
        session.add(cart_item)

    await session.commit()
    await callback.answer("✅ Товар добавлен в корзину!", show_alert=True)

    # Обновляем клавиатуру на сообщении товара
    product = await session.get(Product, product_id)
    await callback.message.edit_reply_markup(
        reply_markup=product_detail_kb(product_id, in_cart=True)
    )

# Удаление из корзины
@router.callback_query(F.data.startswith("remove_from_cart_"))
async def remove_from_cart(callback: CallbackQuery, session: AsyncSession):
    product_id = int(callback.data.split("_")[3])
    user_tg_id = callback.from_user.id

    user = (await session.scalars(select(User).where(User.telegram_id == user_tg_id))).first()
    if not user:
        return

    await session.execute(
        delete(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    await session.commit()
    await callback.answer("🗑 Товар удалён из корзины", show_alert=True)

    # Обновляем клавиатуру
    product = await session.get(Product, product_id)
    await callback.message.edit_reply_markup(
        reply_markup=product_detail_kb(product_id, in_cart=False)
    )

# Редактирование количества (заглушка — можно расширить до FSM)

@router.callback_query(F.data.startswith("edit_qty_"))
async def start_edit_quantity(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    product_id = int(callback.data.split("_")[2])

    # Получаем telegram_id пользователя
    user_tg_id = callback.from_user.id
    user = (await session.scalars(select(User).where(User.telegram_id == user_tg_id))).first()
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return

    # Находим элемент корзины
    cart_item = (await session.scalars(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )).first()

    if not cart_item:
        await callback.answer("Товар не найден в корзине", show_alert=True)
        return

    # Сохраняем product_id и cart_item.id в состоянии
    await state.update_data(product_id=product_id, cart_item_id=cart_item.id)

    # Получаем товар для отображения названия
    product = await session.get(Product, product_id)

    await callback.message.edit_text(
        f"✏️ Введите новое количество для товара:\n\n<b>{product.name}</b>\n\n"
        f"Текущее количество: {cart_item.quantity}\n"
        f"Отменить: /cancel",
        parse_mode="HTML"
    )
    await state.set_state(CartEditStates.waiting_for_quantity)
    await callback.answer()


@router.message(Command("cancel"), CartEditStates.waiting_for_quantity)
async def cancel_edit_quantity(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    await message.answer("❌ Редактирование количества отменено.")

    # Опционально: вернуть последний просмотренный товар
    # Можно сохранить product_id в состоянии при входе в FSM
    data = await state.get_data()
    if 'product_id' in data:
        product = await session.get(Product, data['product_id'])
        if product:
            await message.answer(
                f"<b>{product.name}</b>\n\n{product.description}\n\n💰 <b>{product.price} руб.</b>",
                reply_markup=product_detail_kb(product.id, in_cart=True),
                parse_mode="HTML"
            )


@router.message(CartEditStates.waiting_for_quantity)
async def process_quantity_input(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    product_id = data['product_id']
    cart_item_id = data['cart_item_id']

    try:
        quantity = int(message.text)
        if quantity <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Пожалуйста, введите целое положительное число:")
        return

    # Обновляем количество в БД
    cart_item = await session.get(CartItem, cart_item_id)
    if not cart_item:
        await message.answer("❌ Товар не найден в корзине.")
        await state.clear()
        return

    cart_item.quantity = quantity
    await session.commit()

    # Получаем товар для обновления сообщения
    product = await session.get(Product, product_id)

    await message.answer(
        f"✅ Количество товара <b>{product.name}</b> изменено на {quantity} шт.",
        parse_mode="HTML"
    )

    # Возвращаем клавиатуру товара
    await message.answer(
        f"<b>{product.name}</b>\n\n{product.description}\n\n💰 <b>{product.price} руб.</b>",
        reply_markup=product_detail_kb(product_id, in_cart=True),
        parse_mode="HTML"
    )

    await state.clear()

# Просмотр корзины (уже реализовано в start.py, но можно дублировать сюда для callback)
@router.callback_query(F.data == "view_cart")
async def view_cart_callback(callback: CallbackQuery, session: AsyncSession):
    user_tg_id = callback.from_user.id
    user = (await session.scalars(select(User).where(User.telegram_id == user_tg_id))).first()
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return

    cart_items = (await session.scalars(
        select(CartItem).where(CartItem.user_id == user.id).options(selectinload(CartItem.product))
    )).all()

    if not cart_items:
        await callback.answer("Корзина пуста", show_alert=True)
        return

    total = sum(item.quantity * item.product.price for item in cart_items)
    text = "🛒 <b>Ваша корзина</b>:\n\n"
    for item in cart_items:
        text += f"▪️ {item.product.name}\n  {item.quantity} × {item.product.price} = <b>{item.quantity * item.product.price} руб.</b>\n"

    text += f"\n<b>Итого: {total} руб.</b>"

    await callback.message.edit_text(text, reply_markup=cart_kb(cart_items), parse_mode="HTML")

# Удаление одной позиции из корзины
@router.callback_query(F.data.startswith("delete_cart_item_"))
async def delete_cart_item(callback: CallbackQuery, session: AsyncSession):
    item_id = int(callback.data.split("_")[3])
    await session.execute(delete(CartItem).where(CartItem.id == item_id))
    await session.commit()
    await callback.answer("🗑 Позиция удалена", show_alert=True)

    # Обновляем корзину
    user_tg_id = callback.from_user.id
    user = (await session.scalars(select(User).where(User.telegram_id == user_tg_id))).first()
    if not user:
        return

    cart_items = (await session.scalars(
        select(CartItem).where(CartItem.user_id == user.id).options(selectinload(CartItem.product))
    )).all()

    total = sum(item.quantity * item.product.price for item in cart_items) if cart_items else 0
    text = "🛒 <b>Ваша корзина</b>:\n\n"
    if cart_items:
        for item in cart_items:
            text += f"▪️ {item.product.name}\n  {item.quantity} × {item.product.price} = <b>{item.quantity * item.product.price} руб.</b>\n"
        text += f"\n<b>Итого: {total} руб.</b>"
        await callback.message.edit_text(text, reply_markup=cart_kb(cart_items), parse_mode="HTML")
    else:
        await callback.message.edit_text("🛒 Корзина пуста", reply_markup=None)

# Редактирование позиции (заглушка)
@router.callback_query(F.data.startswith("edit_cart_item_"))
async def edit_cart_item(callback: CallbackQuery):
    await callback.answer("✏️ Редактирование количества — в разработке", show_alert=True)

# Назад к каталогу
@router.callback_query(F.data == "back_to_catalog")
async def back_to_catalog(callback: CallbackQuery, session: AsyncSession):
    from models.category import Category
    categories = (await session.scalars(select(Category))).all()
    await callback.message.edit_text("📂 Выберите категорию:", reply_markup=categories_kb(categories))

# Назад к товарам (внутри категории)
@router.callback_query(F.data.startswith("back_to_products_"))
async def back_to_products(callback: CallbackQuery, session: AsyncSession):
    product_id = int(callback.data.split("_")[3])
    # Получаем категорию товара
    product = await session.get(Product, product_id)
    if not product:
        return

    products = (await session.scalars(select(Product).where(Product.category_id == product.category_id))).all()
    await callback.message.edit_text(
        f"📦 Товары в категории:",
        reply_markup=products_kb(products, product.category_id)
    )