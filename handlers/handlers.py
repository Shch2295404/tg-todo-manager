"""
Модуль с обработчиками команд Telegram-бота.
Содержит логику для добавления, просмотра и экспорта задач.
"""

import csv
import io
from datetime import datetime, timezone, timedelta

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command

from database import add_task, get_all_tasks

# Московский часовой пояс (UTC+3)
MOSCOW_TZ = timezone(timedelta(hours=3))

# Создаем роутер для регистрации обработчиков
router = Router()


class AddTaskState(StatesGroup):
    """Группа состояний для процесса добавления задачи."""
    waiting_for_text = State()


# Клавиатура для отмены действия
cancel_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="❌ Отменить")]],
    resize_keyboard=True
)


@router.message(Command("start"))
async def cmd_start(message: Message):
    """
    Обработчик команды /start.
    Отправляет приветственное сообщение с описанием доступных команд.
    """
    welcome_text = (
        f"Привет, {message.from_user.full_name}! 👋\n\n"
        "Я бот для учета задач. Вот что я умею:\n"
        "/add — Добавить новую задачу\n"
        "/list — Показать все ваши задачи\n"
        "/list_csv — Выгрузить задачи в файл CSV\n\n"
        "Для начала работы используйте /add"
    )
    await message.answer(welcome_text)


@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext):
    """
    Обработчик команды /add.
    Запускает процесс добавления задачи, запрашивая текст.
    """
    # Устанавливаем состояние ожидания текста задачи
    await state.set_state(AddTaskState.waiting_for_text)
    await message.answer(
        "Введите текст задачи:\n"
        "(для отмены нажмите кнопку '❌ Отменить' или введите /cancel)",
        reply_markup=cancel_kb
    )


@router.message(Command("cancel"))
@router.message(F.text == "❌ Отменить")
async def cmd_cancel(message: Message, state: FSMContext):
    """
    Обработчик команды /cancel и кнопки отмены.
    Сбрасывает текущее состояние и отменяет действие.
    """
    # Получаем текущее состояние
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Нет активного действия для отмены.")
        return
    
    # Сбрасываем состояние
    await state.clear()
    await message.answer(
        "Действие отменено.",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(AddTaskState.waiting_for_text)
async def process_add_task(message: Message, state: FSMContext):
    """
    Обработчик ввода текста задачи.
    Сохраняет задачу в базу данных и завершает состояние.
    """
    # Игнорируем кнопку отмены, если она пришла сюда
    if message.text == "❌ Отменить":
        return
    
    # Получаем текст задачи
    task_text = message.text.strip()
    
    if not task_text:
        await message.answer("Текст задачи не может быть пустым. Попробуйте снова.")
        return
    
    # Добавляем задачу в БД (передаём user_id и имя автора)
    user_id = message.from_user.id
    author = message.from_user.full_name
    add_task(user_id, task_text, author)
    
    # Очищаем состояние
    await state.clear()
    
    await message.answer(
        f"✅ Задача добавлена:\n{task_text}",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(Command("list"))
async def cmd_list(message: Message):
    """
    Обработчик команды /list.
    Выводит все задачи пользователя в чат с указанием автора и времени (МСК).
    """
    user_id = message.from_user.id
    tasks = get_all_tasks(user_id)
    
    if not tasks:
        await message.answer("У вас пока нет задач. Добавьте первую командой /add")
        return
    
    # Формируем текст списка задач
    tasks_text = "📋 <b>Ваши задачи:</b>\n\n"
    for idx, task in enumerate(tasks, start=1):
        # task: (id, text, user_id, author, created_at)
        created_at_utc = datetime.fromisoformat(task[4])
        created_at_msk = created_at_utc.replace(tzinfo=timezone.utc).astimezone(MOSCOW_TZ)
        created_at_str = created_at_msk.strftime("%d.%m.%Y %H:%M")
        
        tasks_text += f"{idx}. {task[1]}\n"
        tasks_text += f"   👤 {task[3]}  |  📅 {created_at_str}\n\n"
    
    await message.answer(tasks_text, parse_mode="HTML")


@router.message(Command("list_csv"))
async def cmd_list_csv(message: Message):
    """
    Обработчик команды /list_csv.
    Экспортирует все задачи пользователя в CSV-файл и отправляет его.
    Файл в кодировке utf-8-sig для корректного открытия в Excel.
    """
    user_id = message.from_user.id
    tasks = get_all_tasks(user_id)
    
    if not tasks:
        await message.answer("У вас пока нет задач для экспорта.")
        return
    
    # Создаем CSV в памяти с кодировкой utf-8-sig для Excel
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Заголовки CSV
    # Экспериментальная часть: здесь можно добавить дополнительные колонки
    # Например: writer.writerow(["ID", "Текст", "Автор", "Дата создания", "Статус", "Категория"])
    writer.writerow(["ID", "Текст", "Автор", "Дата создания (МСК)"])
    
    # Записываем задачи
    for task in tasks:
        # task: (id, text, user_id, author, created_at)
        created_at_utc = datetime.fromisoformat(task[4])
        created_at_msk = created_at_utc.replace(tzinfo=timezone.utc).astimezone(MOSCOW_TZ)
        created_at_str = created_at_msk.strftime("%d.%m.%Y %H:%M")
        
        # Экспериментальная часть: можно добавить значения по умолчанию для новых колонок
        # Например: writer.writerow([task[0], task[1], task[3], created_at_str, "Новая", "Общая"])
        writer.writerow([task[0], task[1], task[3], created_at_str])
    
    # Получаем байты CSV
    csv_content = output.getvalue()
    output.close()
    
    # Создаем файл для отправки
    filename = f"tasks_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    # Отправляем CSV-файл пользователю (используем BufferedInputFile)
    csv_file = BufferedInputFile(
        file=csv_content.encode("utf-8-sig"),
        filename=filename
    )
    
    await message.answer_document(
        document=csv_file,
        caption=f"📄 Выгрузка задач ({len(tasks)} шт.)"
    )
