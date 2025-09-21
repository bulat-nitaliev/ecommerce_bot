# bot/handlers/admin/orders.py
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from keyboards.inline import admin_orders_kb, admin_order_status_kb
from models.order import Order, OrderStatus
from config import settings

router = Router()

# Команда /orders — только для админов
@router.message(Command("orders"))
async def cmd_view_orders(message: Message, session: AsyncSession):
    if message.from_user.id not in settings.ADMIN_IDS:
        await message.answer("🚫 У вас нет доступа к админке.")
        return

    orders = (await session.scalars(select(Order).order_by(Order.id.desc()))).all()
    if not orders:
        await message.answer("📭 Нет заказов.")
        return

    await message.answer("📋 Список заказов:", reply_markup=admin_orders_kb(orders))

# Просмотр деталей заказа
@router.callback_query(F.data.startswith("admin_order_"))
async def view_order_detail(callback: CallbackQuery, session: AsyncSession):
    order_id = int(callback.data.split("_")[2])
    order = await session.get(Order, order_id)

    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return

    text = (
        f"<b>Заказ #{order.id}</b>\n"
        f"Пользователь: {order.contact_name}\n"
        f"Телефон: {order.contact_phone}\n"
        f"Адрес: {order.delivery_address}\n"
        f"Сумма: {order.total_amount} руб.\n"
        f"Статус: <b>{order.status.value}</b>\n"
        f"Создан: {order.created_at.strftime('%Y-%m-%d %H:%M') if hasattr(order, 'created_at') else '—'}"
    )

    await callback.message.edit_text(
        text,
        reply_markup=admin_order_status_kb(order_id),
        parse_mode="HTML"
    )

# Изменение статуса заказа
@router.callback_query(F.data.startswith("admin_set_status_"))
async def set_order_status(callback: CallbackQuery, session: AsyncSession):
    parts = callback.data.split("_")
    order_id = int(parts[3])
    new_status = parts[4]

    order = await session.get(Order, order_id)
    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return

    try:
        order.status = OrderStatus[new_status.upper()]
        await session.commit()
        await callback.answer(f"✅ Статус изменён на {new_status}", show_alert=True)
        # Обновляем сообщение
        text = (
            f"<b>Заказ #{order.id}</b>\n"
            f"Пользователь: {order.contact_name}\n"
            f"Телефон: {order.contact_phone}\n"
            f"Адрес: {order.delivery_address}\n"
            f"Сумма: {order.total_amount} руб.\n"
            f"Статус: <b>{order.status.value}</b>\n"
            f"Создан: {order.created_at.strftime('%Y-%m-%d %H:%M') if hasattr(order, 'created_at') else '—'}"
        )
        await callback.message.edit_text(
            text,
            reply_markup=admin_order_status_kb(order_id),
            parse_mode="HTML"
        )
    except KeyError:
        await callback.answer("Неверный статус", show_alert=True)

# bot/handlers/admin/orders.py — добавь в начало:

@router.callback_query(F.data == "admin_view_orders")
async def admin_view_orders(callback: CallbackQuery, session: AsyncSession):
    orders = (await session.scalars(select(Order).order_by(Order.id.desc()))).all()
    if not orders:
        await callback.answer("📭 Нет заказов.", show_alert=True)
        return

    await callback.message.edit_text("📋 Список заказов:", reply_markup=admin_orders_kb(orders))