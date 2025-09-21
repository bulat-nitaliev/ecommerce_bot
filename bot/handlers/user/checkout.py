from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from utils.states import CheckoutStates
from keyboards.inline import delivery_kb, confirm_order_kb
from models.user import User
from models.order import Order, OrderItem
from models.product import Product
from models.cart import CartItem
import uuid
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

router = Router()

@router.callback_query(F.data == "checkout_start")
async def start_checkout(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("👤 Введите ваше имя:")
    await state.set_state(CheckoutStates.waiting_for_name)

@router.message(CheckoutStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("📱 Введите ваш телефон:")
    await state.set_state(CheckoutStates.waiting_for_phone)

@router.message(CheckoutStates.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await message.answer("🏠 Введите адрес доставки:")
    await state.set_state(CheckoutStates.waiting_for_address)

@router.message(CheckoutStates.waiting_for_address)
async def process_address(message: Message, state: FSMContext, session):
    await state.update_data(address=message.text)
    data = await state.get_data()
    # TODO: сохранить в User
    

    stmt = select(User).where(User.telegram_id == message.from_user.id)
    user = await session.scalar(stmt)

    if not user:
        user = User(
            telegram_id=message.from_user.id,
            full_name=data['name'],  # или message.from_user.full_name
            phone=data['phone'],
            address=data['address']
        )
        session.add(user)
        await session.flush()  # чтобы получить user.id
        
    else:
        # Обновляем контактные данные
        user.full_name = data['name']
        user.phone = data['phone']
        user.address = data['address']
        await session.commit()

    await message.answer("🚚 Выберите способ доставки:", reply_markup=delivery_kb())
    await state.set_state(CheckoutStates.waiting_for_delivery)

@router.callback_query(F.data.startswith("delivery_"), CheckoutStates.waiting_for_delivery)
async def process_delivery(callback: CallbackQuery, state: FSMContext, session):
    delivery_type = callback.data.split("_")[1]
    await state.update_data(delivery=delivery_type)

    data = await state.get_data()
    print(data, callback.from_user.id)
    # Формируем заказ
    stmt = select(User).where(User.telegram_id == callback.from_user.id)
    user = await session.scalar(stmt)
    user_id = user.id
    # cart_items = await session.scalars(select(CartItem).where(CartItem.user_id == user_id))
    # total = sum(item.quantity * item.product.price for item in cart_items)

    # order = Order(
    #     user_id=user_id,
    #     total_amount=total,
    #     delivery_address=data['address'],
    #     contact_phone=data['phone'],
    #     contact_name=data['name']
    # )
    # session.add(order)
    # await session.flush()

    # for item in cart_items:
    #     order_item = OrderItem(
    #         order_id=order.id,
    #         product_id=item.product_id,
    #         quantity=item.quantity,
    #         price_at_time=item.product.price
    #     )
    #     session.add(order_item)

    # # Очищаем корзину
    # await session.execute(delete(CartItem).where(CartItem.user_id == user_id))

    # await session.commit()
    

    # 1. Получаем данные для OrderItem — один JOIN-запрос
    order_items_data_stmt = (
        select(
            CartItem.product_id,
            CartItem.quantity,
            Product.price.label("price_at_time")
        )
        .select_from(CartItem)
        .join(Product, CartItem.product_id == Product.id)
        .where(CartItem.user_id == user_id)
    )
    order_items_data = (await session.execute(order_items_data_stmt)).all()

    # 2. Считаем total — один агрегирующий запрос
    total_stmt = (
        select(func.sum(CartItem.quantity * Product.price).label("total"))
        .select_from(CartItem)
        .join(Product, CartItem.product_id == Product.id)
        .where(CartItem.user_id == user_id)
    )
    total_result = await session.scalar(total_stmt)
    total = float(total_result) if total_result else 0.0

    # 3. Создаём заказ
    order = Order(
        user_id=user_id,
        total_amount=total,
        delivery_address=data['address'],
        contact_phone=data['phone'],
        contact_name=data['name']
    )
    session.add(order)
    await session.flush()  # Получаем order.id

    # 4. Создаём OrderItem из предзагруженных данных
    for product_id, quantity, price_at_time in order_items_data:
        order_item = OrderItem(
            order_id=order.id,
            product_id=product_id,
            quantity=quantity,
            price_at_time=price_at_time
        )
        session.add(order_item)

    # 5. Очищаем корзину
    await session.execute(delete(CartItem).where(CartItem.user_id == user_id))

    await session.commit()

    await callback.message.edit_text(
        f"✅ Заказ оформлен!\nНомер: #{order.id}\nСумма: {total} руб.\nСтатус: {order.status.value}",
        reply_markup=None
    )
    await state.clear()




# Назад в корзину из выбора доставки
@router.callback_query(F.data == "back_to_cart")
async def back_to_cart(callback: CallbackQuery, session: AsyncSession):
    from bot.handlers.user.cart import view_cart_callback
    await view_cart_callback(callback, session)

# Выбор типа доставки
@router.callback_query(F.data.startswith("delivery_"))
async def choose_delivery(callback: CallbackQuery, state: FSMContext):
    delivery_type = callback.data.split("_")[1]
    await state.update_data(delivery=delivery_type)
    await callback.message.edit_text(
        "🔁 Пожалуйста, подтвердите заказ.\n\n"
        "После подтверждения с вами свяжется менеджер.",
        reply_markup=confirm_order_kb()
    )

# Подтверждение заказа (заглушка — можно расширить)
@router.callback_query(F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    # Здесь должна быть логика создания заказа (как в предыдущем коде)
    await callback.message.edit_text(
        "✅ Заказ подтверждён! С вами свяжутся в ближайшее время.\n"
        "Спасибо за покупку! ❤️",
        reply_markup=None
    )
    await state.clear()

# Отмена заказа
@router.callback_query(F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Оформление заказа отменено.", reply_markup=None)