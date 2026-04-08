"""
Модуль для работы с базой данных SQLite.
Содержит функции для инициализации БД, добавления и получения задач.
"""

import sqlite3
import os

# Путь к файлу базы данных (в той же директории, что и проект)
DB_PATH = os.path.join(os.path.dirname(__file__), "tasks.db")


def get_connection():
    """
    Создает и возвращает новое соединение с базой данных.
    Включает поддержку внешних ключей.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Для доступа к полям по именам
    return conn


def init_db():
    """
    Инициализирует базу данных: создает таблицу tasks, если она не существует.
    Вызывается при запуске бота.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Создаем таблицу задач
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            author TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


def add_task(user_id: int, text: str, author: str):
    """
    Добавляет новую задачу в базу данных.
    
    Args:
        user_id: ID пользователя Telegram
        text: Текст задачи
        author: Имя пользователя, создавшего задачу
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO tasks (text, user_id, author) VALUES (?, ?, ?)",
        (text, user_id, author)
    )
    
    conn.commit()
    conn.close()


def get_all_tasks(user_id: int):
    """
    Получает все задачи указанного пользователя.
    Задачи сортируются по дате создания (новые сверху).
    
    Args:
        user_id: ID пользователя Telegram
    
    Returns:
        Список кортежей с данными задач
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT id, text, user_id, author, created_at FROM tasks WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    )
    
    tasks = cursor.fetchall()
    conn.close()
    
    # Преобразуем sqlite3.Row в обычные кортежи для удобства
    return [tuple(task) for task in tasks]
