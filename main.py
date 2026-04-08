"""
Основной файл запуска Telegram-бота.
Инициализирует бота, регистрирует обработчики и запускает polling.
"""

import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import init_db
from handlers.handlers import router


async def main():
    """
    Главная функция бота.
    Загружает конфигурацию, инициализирует БД и запускает бота.
    """
    # Загружаем переменные окружения из .env файла
    load_dotenv()
    
    # Получаем токен бота из переменных окружения
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token:
        raise ValueError("Токен бота не найден. Проверьте файл .env")
    
    # Инициализируем базу данных
    init_db()
    print("✅ База данных инициализирована")
    
    # Создаем объекты бота и диспетчера
    # MemoryStorage хранит состояния FSM в памяти (до перезапуска)
    bot = Bot(token=bot_token)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутер с обработчиками
    dp.include_router(router)
    
    print("🤖 Бот запущен и ожидает сообщения...")
    
    # Запускаем polling (получение обновлений от Telegram)
    await dp.start_polling(bot)


if __name__ == "__main__":
    # Запускаем главную асинхронную функцию
    asyncio.run(main())
