# 🛍️ Telegram E-Commerce Бот

Полнофункциональный интернет-магазин в Telegram с корзиной, оформлением заказов и админ-панелью.

Разработан с использованием современного стека: aiogram 3.x, SQLAlchemy 2.0+, PostgreSQL, Alembic, pydantic-settings.

## ✅ Функционал

### 🛒 Для пользователей:

Просмотр категорий и товаров
Детальная информация о товаре (название, описание, цена, фото)
Добавление/удаление товаров в корзину
Изменение количества товаров
Оформление заказа (сбор имени, телефона, адреса, выбор доставки)
Генерация уникального номера заказа

### 👨‍💼 Для администраторов:

/admin — вход в админ-панель (доступ по ADMIN_IDS)
Добавление новых товаров (название, описание, цена, фото, категория)
Редактирование существующих товаров
Просмотр списка заказов
Изменение статуса заказа (pending → confirmed → shipped → delivered → cancelled)

## 🚀 Технологии

Telegram Bot Framework: aiogram 3.10+
База данных: PostgreSQL 15+
ORM: SQLAlchemy 2.0+ (асинхронный)
Миграции: Alembic
Конфигурация: pydantic-settings + .env
FSM: Встроенный в aiogram для многошаговых сценариев
Архитектура: Чистый, модульный код — легко расширять и поддерживать

## 📦 Установка и запуск

1. Клонирование репозитория

```
git clone https://github.com/bulat-nitaliev/ecommerce_bot.git
cd ecommerce_bot
```

2. Создание виртуального окружения и установка зависимостей

```

python -m venv venv
source venv/bin/activate # Linux/Mac

# или

venv\Scripts\activate # Windows

pip install -r requirements.txt 3. Настройка окружения
```

Создайте файл .env в корне проекта:

```
BOT_TOKEN=1234567890:ABCdefGHIjklssssaMNOpqrSTUvwxYZ
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ecommerce_db
ADMIN_IDS=[123456789, 987654321] # Замените на свои Telegram ID
```

#### 💡 Как узнать свой Telegram ID? — напишите боту @userinfobot

4. Создание структуры БД
   Запустите миграции:

```

alembic upgrade head
```

#### ⚠️ Убедитесь, что PostgreSQL запущен и база ecommerce_db существует, либо измените DATABASE_URL.

5. Создание папки для медиафайлов

```

mkdir -p media/products
```

6. Запуск бота

```
python bot/main.py
```

### ✅ Бот готов к использованию!

### 🐳 Запуск с Docker

Проект поддерживает запуск в контейнерах через docker-compose. Всё, что нужно — установленный Docker и Docker Compose.

#### 📦 1. Сборка и запуск

```
# Запусти контейнеры
docker-compose up --build
```

#### ⚙️ 2. Инициализация базы данных

После первого запуска обязательно выполни миграции и добавь тестовые категории:

#### ✅ Шаг 1: Примени миграции Alembic

```
docker-compose exec bot alembic upgrade head
```

#### ✅ Шаг 2: Добавь категории (через psql или скрипт)

Подключись к БД и добавь категории вручную:

```
docker-compose exec postgres psql -U postgres -d bot_db
sql


INSERT INTO categories (name) VALUES
('Электроника'),
('Одежда'),
('Книги'),
('Дом и сад');
```

Или создай скрипт init_data.py и запусти его:

```
docker-compose exec bot python init_data.py
```

#### Пример init_data.py:

python

```
# init_data.py
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from database.session import AsyncSessionLocal
from models.category import Category

async def main():
    async with AsyncSessionLocal() as session:
        categories = ["Электроника", "Одежда", "Книги", "Дом и сад"]
        for name in categories:
            session.add(Category(name=name))
        await session.commit()

if __name__ == "__main__":
    asyncio.run(main())
```

#### 🚀 3. Готово!

Бот запущен и доступен в Telegram.
Админка доступна по команде /admin для пользователей из ADMIN_IDS.

#### ✅ Всё работает “из коробки” — достаточно выполнить 3 шага:

```
docker-compose up --build
docker-compose exec bot alembic upgrade head
Добавить категории (вручную или скриптом)
```

### 🧩 Структура проекта

```
ecommerce_bot/
├── bot/
│ ├── main.py # точка входа
│ ├── handlers/
│ │ ├── user/
│ │ │ ├── start.py # старт, меню
│ │ │ ├── catalog.py # каталог, товары
│ │ │ ├── cart.py # корзина
│ │ │ └── checkout.py # оформление заказа
│ │ └── admin/
│ │ ├── products.py # управление товарами
│ │ └── orders.py # управление заказами
│ ├── keyboards/
│ │ ├── inline.py # инлайн-клавиатуры
│ │ └── reply.py # reply-клавиатуры
│ └── utils/
│ └── states.py # FSM состояния
├── models/ # SQLAlchemy модели
│ ├── base.py
│ ├── category.py
│ ├── product.py
│ ├── cart.py
│ ├── order.py
│ └── user.py
├── database/
│ ├── engine.py
│ └── session.py
├── migrations/ # Alembic миграции
├── config.py # настройки через pydantic
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### 🧪 Пример использования

Пользователь отправляет /start → видит главное меню.
Переходит в Каталог → выбирает категорию → товар.
Нажимает ➕ Добавить в корзину.
Открывает 🛒 Корзину → видит список, может изменить количество или удалить.
Нажимает ✅ Оформить заказ → вводит имя, телефон, адрес → выбирает доставку → подтверждает.
Получает номер заказа.
Администратор заходит через /admin → видит заказ → меняет статус → пользователь может быть уведомлён (опционально).

### 🛠️ Администрирование

Команды для админов:
/admin — открыть админ-панель
/orders — просмотреть все заказы

### Возможности в админке:

#### ➕ Добавить товар

#### ✏️ Редактировать товар

#### 📋 Просмотр заказов

#### 🔄 Изменить статус заказа

#### 🧑‍💻 Разработчик

#### Bulat Nitaliev

#### Midlle Python Developer | Telegram Bot Specialist

#### [nibulat924@gmail.com] | [@bulat_nitaliev]

📄 Лицензия
MIT License — используйте, модифицируйте, внедряйте свободно.

#### 🚀 Что можно добавить (идеи для развития)

#### 📩 Интеграция с Stripe / YooKassa для оплаты

#### 📊 Экспорт заказов в Excel/Google Sheets

#### 📸 Карусель фото для товаров

#### 📍 Отправка геолокации для адреса доставки

#### 📈 Аналитика продаж в админке
