from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

def categories_kb(categories):
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"category_{cat.id}")
    builder.adjust(2)
    return builder.as_markup()

def products_kb(products, category_id):
    builder = InlineKeyboardBuilder()
    for p in products:
        builder.button(text=p.name, callback_data=f"product_{p.id}")
    builder.button(text="⬅️ Назад", callback_data=f"back_to_catalog")
    builder.adjust(1)
    return builder.as_markup()

def product_detail_kb(product_id, in_cart=False):
    builder = InlineKeyboardBuilder()
    if not in_cart:
        builder.button(text="➕ Добавить в корзину", callback_data=f"add_to_cart_{product_id}")
    else:
        # builder.button(text="✏️ Изменить кол-во", callback_data=f"edit_qty_{product_id}")
        builder.button(text="🗑 Удалить", callback_data=f"remove_from_cart_{product_id}")
    # builder.button(text="🛒 Корзина", callback_data="view_cart",)
    # builder.button(text="⬅️ Назад к товарам", callback_data=f"back_to_products_{product_id}")
    builder.adjust(2)
    return builder.as_markup()

def cart_kb(cart_items):
    builder = InlineKeyboardBuilder()
    for item in cart_items:
        builder.button(text=f"✏️ {item.product.name}", callback_data=f"edit_qty_{item.product.id}")
        builder.button(text="🗑", callback_data=f"delete_cart_item_{item.id}")
    builder.button(text="✅ Оформить заказ", callback_data="checkout_start")
    builder.button(text="⬅️ К товарам", callback_data="back_to_catalog")
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def delivery_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="🚚 Курьером", callback_data="delivery_courier")
    builder.button(text="🏢 Самовывоз", callback_data="delivery_pickup")
    builder.button(text="⬅️ Назад", callback_data="back_to_cart")
    builder.adjust(1)
    return builder.as_markup()

def confirm_order_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data="confirm_order")
    builder.button(text="❌ Отменить", callback_data="cancel_order")
    return builder.as_markup()

def admin_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить товар", callback_data="admin_add_product")
    builder.button(text="✏️ Редактировать товар", callback_data="admin_edit_product")
    builder.button(text="📋 Заказы", callback_data="admin_view_orders")
    builder.adjust(1)
    return builder.as_markup()

def admin_orders_kb(orders):
    builder = InlineKeyboardBuilder()
    for order in orders:
        builder.button(text=f"Заказ #{order.id} ({order.status.value})", callback_data=f"admin_order_{order.id}")
    builder.button(text="⬅️ Назад", callback_data="admin_back")
    builder.adjust(1)
    return builder.as_markup()

def admin_order_status_kb(order_id):
    builder = InlineKeyboardBuilder()
    for status in ["confirmed", "shipped", "delivered", "cancelled"]:
        builder.button(text=f"🔁 {status}", callback_data=f"admin_set_status_{order_id}_{status}")
    builder.button(text="⬅️ Назад к заказам", callback_data="admin_view_orders")
    builder.adjust(1)
    return builder.as_markup()