from aiogram.fsm.state import State, StatesGroup

class CheckoutStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_address = State()
    waiting_for_delivery = State()
    confirm_order = State()

class AdminProductStates(StatesGroup):
    waiting_for_category = State()
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_photo = State()


class CartEditStates(StatesGroup):
    waiting_for_quantity = State()


class AdminProductEditStates(StatesGroup):
    waiting_for_product_id = State()
    waiting_for_field = State()
    waiting_for_new_value = State()
    waiting_for_new_photo = State()