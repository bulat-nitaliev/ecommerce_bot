from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models.category import Category
from models.product import Product
from config import settings
from keyboards.inline import admin_kb
from utils.states import AdminProductEditStates


router = Router()

class AdminProductStates(StatesGroup):
    waiting_for_category = State()
    waiting_for_name = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_photo = State()


@router.callback_query(F.data == "admin_add_product")
async def start_add_product(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    categories = (await session.scalars(select(Category))).all()
    if not categories:
        await callback.message.edit_text("❌ Сначала добавьте категории через БД или консоль.")
        return

    cats_text = "\n".join([f"{c.id}. {c.name}" for c in categories])
    await callback.message.edit_text(
        f"📂 Введите ID категории:\n\n{cats_text}",
        reply_markup=None
    )
    await state.set_state(AdminProductStates.waiting_for_category)


@router.message(AdminProductStates.waiting_for_category)
async def process_category_id(message: Message, state: FSMContext, session: AsyncSession):
    try:
        category_id = int(message.text)
        category = await session.get(Category, category_id)
        if not category:
            raise ValueError
    except (ValueError, TypeError):
        await message.answer("❌ Неверный ID категории. Попробуйте снова:")
        return

    await state.update_data(category_id=category_id)
    await message.answer("✏️ Введите название товара:")
    await state.set_state(AdminProductStates.waiting_for_name)


@router.message(AdminProductStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("📝 Введите описание товара:")
    await state.set_state(AdminProductStates.waiting_for_description)


@router.message(AdminProductStates.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("💰 Введите цену товара (например, 999.99):")
    await state.set_state(AdminProductStates.waiting_for_price)


@router.message(AdminProductStates.waiting_for_price)
async def process_price(message: Message, state: FSMContext):
    try:
        price = float(message.text)
        if price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Цена должна быть положительным числом. Попробуйте снова:")
        return

    await state.update_data(price=price)
    await message.answer("🖼 Отправьте фото товара (или введите '-' для пропуска):")
    await state.set_state(AdminProductStates.waiting_for_photo)


@router.message(AdminProductStates.waiting_for_photo)
async def process_photo(message: Message, state: FSMContext, session: AsyncSession):
    photo_url = None

    if message.photo:
        # Сохраняем фото локально (можно заменить на S3/Cloudinary)
        photo = message.photo[-1]  # берем самое большое
        file_info = await message.bot.get_file(photo.file_id)
        file_path = f"media/products/{photo.file_id}.jpg"
        await message.bot.download_file(file_info.file_path, file_path)
        photo_url = file_path
    elif message.text.strip() == "-":
        pass
    else:
        await message.answer("❌ Пожалуйста, отправьте фото или введите '-' для пропуска.")
        return

    data = await state.get_data()

    new_product = Product(
        name=data['name'],
        description=data['description'],
        price=data['price'],
        photo_url=photo_url,
        category_id=data['category_id']
    )
    session.add(new_product)
    await session.commit()

    await message.answer("✅ Товар успешно добавлен!", reply_markup=admin_kb())
    await state.clear()



@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    from keyboards.inline import admin_kb
    await callback.message.edit_text("🛠 Панель администратора:", reply_markup=admin_kb())

@router.callback_query(F.data == "admin_edit_product")
async def start_edit_product(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    # Получаем все товары
    products = (await session.scalars(select(Product))).all()
    if not products:
        await callback.message.edit_text("❌ Нет товаров для редактирования.")
        return

    # Формируем список
    text = "✏️ Выберите товар для редактирования:\n\n"
    for p in products:
        text += f"{p.id}. {p.name}\n"

    text += "\nВведите ID товара:"

    await callback.message.edit_text(text)
    await state.set_state(AdminProductEditStates.waiting_for_product_id)



@router.message(AdminProductEditStates.waiting_for_product_id)
async def process_product_id_for_edit(message: Message, state: FSMContext, session: AsyncSession):
    try:
        product_id = int(message.text)
        product = await session.get(Product, product_id)
        if not product:
            raise ValueError
    except (ValueError, TypeError):
        await message.answer("❌ Товар с таким ID не найден. Попробуйте снова:")
        return

    await state.update_data(product_id=product_id)

    # Показываем текущие данные и предлагаем выбрать поле
    text = (
        f"Товар: <b>{product.name}</b>\n"
        f"Описание: {product.description}\n"
        f"Цена: {product.price} руб.\n"
        f"Категория ID: {product.category_id}\n\n"
        "Выберите поле для редактирования:\n"
        "1. Название\n"
        "2. Описание\n"
        "3. Цена\n"
        "4. Категория\n"
        "5. Фото\n\n"
        "Отправьте номер поля:"
    )

    await message.answer(text, parse_mode="HTML")
    await state.set_state(AdminProductEditStates.waiting_for_field)


@router.message(AdminProductEditStates.waiting_for_field)
async def process_field_selection(message: Message, state: FSMContext, session: AsyncSession):
    field_map = {
        "1": "name",
        "2": "description",
        "3": "price",
        "4": "category_id",
        "5": "photo"
    }

    field_choice = message.text.strip()
    if field_choice not in field_map:
        await message.answer("❌ Неверный выбор. Отправьте номер от 1 до 5:")
        return

    field_name = field_map[field_choice]
    await state.update_data(field_to_edit=field_name)

    data = await state.get_data()
    print(data)
    product = await session.get(Product, data['product_id'])
    print(product)

    prompts = {
        "name": f"Текущее название: {product.name}\nВведите новое название:",
        "description": f"Текущее описание: {product.description}\nВведите новое описание:",
        "price": f"Текущая цена: {product.price}\nВведите новую цену (например, 999.99):",
        "category_id": "Введите новый ID категории:",
        "photo": "Отправьте новое фото товара (или введите '-' для удаления текущего):"
    }

    await message.answer(prompts[field_name])

    if field_name == "photo":
        await state.set_state(AdminProductEditStates.waiting_for_new_photo)
    else:
        await state.set_state(AdminProductEditStates.waiting_for_new_value)




@router.message(AdminProductEditStates.waiting_for_new_value)
async def process_new_value(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    product_id = data['product_id']
    field_name = data['field_to_edit']

    product = await session.get(Product, product_id)
    if not product:
        await message.answer("❌ Товар не найден.")
        await state.clear()
        return

    try:
        if field_name == "price":
            new_value = float(message.text)
            if new_value <= 0:
                raise ValueError
        elif field_name == "category_id":
            new_value = int(message.text)
            # Проверяем существование категории
            category = await session.get(Category, new_value)
            if not category:
                raise ValueError("Категория не найдена")
        else:  # name, description
            new_value = message.text.strip()
            if not new_value:
                raise ValueError("Значение не может быть пустым")

        # Обновляем поле
        setattr(product, field_name, new_value)
        await session.commit()

        await message.answer(f"✅ Поле '{field_name}' успешно обновлено!")
        await message.answer("🛠 Панель администратора:", reply_markup=admin_kb())
        await state.clear()

    except ValueError as e:
        error_msg = str(e) if str(e) else "Неверное значение. Попробуйте снова:"
        await message.answer(f"❌ {error_msg}")



@router.message(AdminProductEditStates.waiting_for_new_photo)
async def process_new_photo(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    product_id = data['product_id']

    product = await session.get(Product, product_id)
    if not product:
        await message.answer("❌ Товар не найден.")
        await state.clear()
        return

    if message.photo:
        # Сохраняем новое фото
        photo = message.photo[-1]
        file_info = await message.bot.get_file(photo.file_id)
        file_path = f"media/products/{photo.file_id}.jpg"
        await message.bot.download_file(file_info.file_path, file_path)
        product.photo_url = file_path
        await session.commit()
        await message.answer("✅ Фото успешно обновлено!")
    elif message.text.strip() == "-":
        # Удаляем текущее фото
        product.photo_url = None
        await session.commit()
        await message.answer("✅ Фото удалено!")
    else:
        await message.answer("❌ Пожалуйста, отправьте фото или введите '-' для удаления текущего.")
        return

    await message.answer("🛠 Панель администратора:", reply_markup=admin_kb())
    await state.clear()