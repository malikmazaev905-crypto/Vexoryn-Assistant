
import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

from config import BOT_TOKEN
from database import (
    init_db,
    get_daily_activity,
    save_daily_report,
    get_daily_report,
    get_daily_reports,
    add_task,
    get_tasks,
    complete_task,
    get_task_by_id,
    delete_task,
    get_task_statistics,
    get_category_statistics,
    get_weekly_statistics,
    add_study_session,
    get_study_time_statistics,
    get_study_sessions,
    delete_study_session,
)

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_states = {}

MENU_BUTTONS = {
    "📅 Мой день",
    "🎯 Мои цели",
    "📋 Мои задачи",
    "➕ Добавить задачу",
    "📊 Мой прогресс",
    "📝 Отчёт за день",
    "🗓 Моё расписание",
    "⏱ Учёт времени",
    "🧾 История времени",
    "📚 История отчётов",
}

CATEGORIES = {
    "pentest": "Pentest",
    "ege": "ЕГЭ",
    "english": "English",
    "vexoryn": "VEXORYN AI",
    "finance": "Финансы",
}

STUDY_SUBJECTS = {
    "pentest": "Pentest",
    "ege": "ЕГЭ",
    "english": "English",
}

WEEKDAYS = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]

WEEKLY_SCHEDULE = {
    0: [
        ("ЕГЭ", "Русский язык", 50),
        ("ЕГЭ", "Математика", 50),
        ("Pentest", "Linux", 80),
        ("English", "Английский", 20),
        ("VEXORYN AI", "Развитие проекта", 20),
    ],
    1: [
        ("ЕГЭ", "Информатика", 50),
        ("ЕГЭ", "Русский язык", 50),
        ("Pentest", "Python", 80),
        ("English", "Английский", 20),
    ],
    2: [
        ("ЕГЭ", "Математика", 50),
        ("ЕГЭ", "Информатика", 50),
        ("Pentest", "Компьютерные сети", 80),
        ("English", "Английский", 20),
        ("VEXORYN AI", "Развитие проекта", 20),
    ],
    3: [
        ("ЕГЭ", "Русский язык", 50),
        ("ЕГЭ", "Математика", 50),
        ("Pentest", "Linux", 80),
        ("English", "Английский", 20),
    ],
    4: [
        ("ЕГЭ", "Информатика", 50),
        ("ЕГЭ", "Русский язык", 50),
        ("Pentest", "Python и повторение", 80),
        ("English", "Английский", 20),
        ("VEXORYN AI", "Развитие проекта", 20),
    ],
    5: [
        ("ЕГЭ", "Математика", 50),
        ("ЕГЭ", "Информатика", 50),
        ("Pentest", "Практика в лаборатории", 80),
        ("English", "Английский", 20),
    ],
    6: [],
}


# ==============================
# ФОРМАТИРОВАНИЕ
# ==============================

def format_schedule_day(day_index):
    day_name = WEEKDAYS[day_index]
    tasks = WEEKLY_SCHEDULE[day_index]

    if not tasks:
        return (
            f"🗓 {day_name.upper()}\n\n"
            "Сегодня день отдыха.\n"
            "Восстановление тоже часть прогресса."
        )

    lines = [
        f"📅 {day_name.upper()}",
        "",
        "ТВОИ ЗАДАЧИ:",
        "",
    ]

    total_minutes = 0

    for category, title, minutes in tasks:
        lines.append(f"• [{category}] {title} — {minutes} мин.")
        total_minutes += minutes

    hours = total_minutes // 60
    remaining = total_minutes % 60

    lines.extend([
        "",
        f"Общая нагрузка: {hours} ч {remaining} мин.",
        "",
        "Порядок выполнения выбираешь сам.",
    ])

    return "\n".join(lines)


def format_week_schedule():
    lines = ["🗓 ТВОЁ РАСПИСАНИЕ НА НЕДЕЛЮ", ""]

    for day_index in range(7):
        tasks = WEEKLY_SCHEDULE[day_index]

        lines.append(f"━━ {WEEKDAYS[day_index].upper()} ━━")

        if not tasks:
            lines.append("Отдых")
        else:
            total = sum(task[2] for task in tasks)

            lines.append(
                f"{len(tasks)} задач · {total // 60} ч "
                f"{total % 60} мин."
            )

            for category, title, minutes in tasks:
                lines.append(
                    f"• {category}: {title} ({minutes} мин.)"
                )

        lines.append("")

    return "\n".join(lines)


def format_duration(minutes):
    hours = minutes // 60
    remaining = minutes % 60

    if hours and remaining:
        return f"{hours} ч {remaining} мин."
    elif hours:
        return f"{hours} ч."

    return f"{remaining} мин."


# ==============================
# ГЛАВНОЕ МЕНЮ
# ==============================

def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📅 Мой день"),
                KeyboardButton(text="🎯 Мои цели"),
            ],
            [
                KeyboardButton(text="📋 Мои задачи"),
                KeyboardButton(text="➕ Добавить задачу"),
            ],
            [
                KeyboardButton(text="📊 Мой прогресс"),
                KeyboardButton(text="📝 Отчёт за день"),
            ],
            [
                KeyboardButton(text="🗓 Моё расписание"),
                KeyboardButton(text="⏱ Учёт времени"),
            ],
            [
                KeyboardButton(text="🧾 История времени"),
                KeyboardButton(text="📚 История отчётов"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие...",
    )


def category_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🛡 Pentest",
                    callback_data="category:pentest",
                ),
                InlineKeyboardButton(
                    text="📚 ЕГЭ",
                    callback_data="category:ege",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🇬🇧 English",
                    callback_data="category:english",
                ),
                InlineKeyboardButton(
                    text="💻 VEXORYN AI",
                    callback_data="category:vexoryn",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💰 Финансы",
                    callback_data="category:finance",
                ),
            ],
        ]
    )


def study_subject_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🛡 Pentest",
                    callback_data="study:pentest",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📚 ЕГЭ",
                    callback_data="study:ege",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🇬🇧 English",
                    callback_data="study:english",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data="study:cancel",
                ),
            ],
        ]
    )


# ==============================
# ЕЖЕДНЕВНЫЙ ОТЧЁТ
# ==============================

def report_note_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data="report_no_note",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Отмена",
                    callback_data="report_cancel",
                ),
            ],
        ]
    )


def report_preview_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Сохранить отчёт",
                    callback_data="report_save",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data="report_cancel",
                ),
            ],
        ]
    )


def report_overwrite_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Да, перезаписать",
                    callback_data="report_overwrite",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Нет, отмена",
                    callback_data="report_cancel",
                ),
            ],
        ]
    )


def format_daily_report(report_date, stats, notes=""):
    lines = [
        "📝 ОТЧЁТ ЗА ДЕНЬ",
        "",
        f"Дата: {report_date}",
        "",
        "━━ ЗАДАЧИ ━━",
        "",
        f"Создано: {stats['created']}",
        f"Выполнено всего: {stats['completed']}",
        f"Осталось: {stats['pending']}",
        f"Выполнено сегодня: {stats['completed_today']}",
        f"Общий прогресс: {stats['percentage']}%",
        "",
        "━━ УЧЕБНОЕ ВРЕМЯ ━━",
        "",
        f"Pentest: {format_duration(stats['pentest_minutes'])}",
        f"ЕГЭ: {format_duration(stats['ege_minutes'])}",
        f"English: {format_duration(stats['english_minutes'])}",
        f"Всего: {format_duration(stats['total_minutes'])}",
        "",
        "━━ ЗАМЕТКА ━━",
        "",
        notes if notes else "Не добавлена.",
    ]

    return "\n".join(lines)


async def show_report_preview(message: Message, user_id: int):
    state = user_states.get(user_id)

    if not state:
        return

    report_text = format_daily_report(
        state["report_date"],
        state["stats"],
        state.get("notes", ""),
    )

    await message.answer(
        report_text,
        reply_markup=report_preview_keyboard(),
    )


async def save_report_to_database(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    user_id = callback.from_user.id
    state = user_states.get(user_id)

    if not state:
        await callback.answer(
            "Данные отчёта не найдены. Создай отчёт заново.",
            show_alert=True,
        )
        return

    stats = state["stats"]

    pentest_hours = stats["pentest_minutes"] / 60
    exam_hours = stats["ege_minutes"] / 60
    english_minutes = stats["english_minutes"]
    notes = state.get("notes", "")

    await save_daily_report(
        user_id,
        state["report_date"],
        pentest_hours,
        exam_hours,
        english_minutes,
        notes,
    )

    report_date = state["report_date"]
    user_states.pop(user_id, None)

    await callback.answer("Отчёт сохранён!")

    if callback.message:
        await callback.message.edit_text(
            "✅ ОТЧЁТ УСПЕШНО СОХРАНЁН\n\n"
            f"Дата: {report_date}\n\n"
            "Данные записаны в базу VEXORYN Assistant."
        )


@dp.callback_query(F.data == "report_no_note")
async def report_no_note_handler(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    user_id = callback.from_user.id
    state = user_states.get(user_id)

    if not state or state.get("step") != "waiting_for_report_note":
        await callback.answer(
            "Создай отчёт заново.",
            show_alert=True,
        )
        return

    state["notes"] = ""
    state["step"] = "report_preview"

    await callback.answer()

    if callback.message:
        await show_report_preview(callback.message, user_id)


@dp.callback_query(F.data == "report_cancel")
async def report_cancel_handler(callback: CallbackQuery):
    if callback.from_user:
        user_states.pop(callback.from_user.id, None)

    await callback.answer("Отчёт отменён.")

    if callback.message:
        await callback.message.edit_text(
            "❌ Создание отчёта отменено.\n\n"
            "Данные не сохранены."
        )


@dp.callback_query(F.data == "report_save")
async def report_save_handler(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    user_id = callback.from_user.id
    state = user_states.get(user_id)

    if not state or state.get("step") != "report_preview":
        await callback.answer(
            "Сначала создай отчёт заново.",
            show_alert=True,
        )
        return

    existing_report = await get_daily_report(
        user_id,
        state["report_date"],
    )

    if existing_report:
        await callback.answer()

        if callback.message:
            await callback.message.edit_text(
                "⚠️ ОТЧЁТ УЖЕ СУЩЕСТВУЕТ\n\n"
                f"Дата: {state['report_date']}\n\n"
                "За этот день уже сохранён отчёт.\n"
                "Перезаписать его новыми данными?",
                reply_markup=report_overwrite_keyboard(),
            )
        return

    await save_report_to_database(callback)


@dp.callback_query(F.data == "report_overwrite")
async def report_overwrite_handler(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    state = user_states.get(callback.from_user.id)

    if not state or state.get("step") != "report_preview":
        await callback.answer(
            "Данные отчёта не найдены.",
            show_alert=True,
        )
        return

    await save_report_to_database(callback)


# ==============================
# ИСТОРИЯ УЧЕБНОГО ВРЕМЕНИ
# ==============================

def study_history_keyboard(sessions):
    buttons = []

    for session_id, subject, minutes, session_date in sessions:
        buttons.append([
            InlineKeyboardButton(
                text=f"🗑 Удалить #{session_id}",
                callback_data=f"study_delete:{session_id}",
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="↩️ Главное меню",
            callback_data="study_history_close",
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def show_study_history(message: Message, user_id: int):
    sessions = await get_study_sessions(user_id)

    if not sessions:
        await message.answer(
            "📭 ИСТОРИЯ УЧЕБНОГО ВРЕМЕНИ\n\n"
            "Записей пока нет.",
            reply_markup=main_menu(),
        )
        return

    lines = [
        "🧾 ИСТОРИЯ УЧЕБНОГО ВРЕМЕНИ",
        "",
        "Последние 30 занятий:",
        "",
    ]

    for session_id, subject, minutes, session_date in sessions:
        subject_name = STUDY_SUBJECTS.get(subject, subject)

        lines.append(
            f"#{session_id} | {session_date}\n"
            f"Направление: {subject_name}\n"
            f"Время: {format_duration(minutes)}"
        )
        lines.append("")

    await message.answer(
        "\n".join(lines),
        reply_markup=study_history_keyboard(sessions),
    )


# ==============================
# ИСТОРИЯ ЕЖЕДНЕВНЫХ ОТЧЁТОВ
# ==============================

def report_history_keyboard(reports):
    buttons = []

    for report in reports:
        report_id, report_date = report[0], report[1]

        buttons.append([
            InlineKeyboardButton(
                text=f"📄 {report_date}",
                callback_data=f"report_view:{report_id}",
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def show_report_history(message: Message, user_id: int):
    reports = await get_daily_reports(user_id, limit=30)

    if not reports:
        await message.answer(
            "📚 ИСТОРИЯ ОТЧЁТОВ\n\n"
            "Сохранённых отчётов пока нет.\n\n"
            "Создай первый отчёт через меню.",
            reply_markup=main_menu(),
        )
        return

    await message.answer(
        "📚 ИСТОРИЯ ОТЧЁТОВ\n\n"
        f"Всего найдено: {len(reports)}\n\n"
        "Выбери дату, чтобы открыть отчёт:",
        reply_markup=report_history_keyboard(reports),
    )


@dp.callback_query(F.data.startswith("report_view:"))
async def report_view_handler(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        report_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер отчёта.",
            show_alert=True,
        )
        return

    reports = await get_daily_reports(
        callback.from_user.id,
        limit=30,
    )

    report = next(
        (item for item in reports if item[0] == report_id),
        None,
    )

    if not report:
        await callback.answer(
            "Отчёт не найден.",
            show_alert=True,
        )
        return

    (
        report_id,
        report_date,
        pentest_hours,
        exam_hours,
        english_minutes,
        notes,
    ) = report

    pentest_minutes = round(float(pentest_hours or 0) * 60)
    exam_minutes = round(float(exam_hours or 0) * 60)
    english_minutes = int(english_minutes or 0)

    total_minutes = (
        pentest_minutes
        + exam_minutes
        + english_minutes
    )

    report_text = (
        "📄 СОХРАНЁННЫЙ ОТЧЁТ\n\n"
        f"Дата: {report_date}\n"
        f"Номер: #{report_id}\n\n"
        "━━ УЧЕБНОЕ ВРЕМЯ ━━\n\n"
        f"Pentest: {format_duration(pentest_minutes)}\n"
        f"ЕГЭ: {format_duration(exam_minutes)}\n"
        f"English: {format_duration(english_minutes)}\n"
        f"Всего: {format_duration(total_minutes)}\n\n"
        "━━ ЗАМЕТКА ━━\n\n"
        f"{notes if notes else 'Не добавлена.'}"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="↩️ К истории отчётов",
                    callback_data="report_history",
                )
            ]
        ]
    )

    await callback.answer()

    if callback.message:
        await callback.message.edit_text(
            report_text,
            reply_markup=keyboard,
        )


@dp.callback_query(F.data == "report_history")
async def report_history_callback(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    await callback.answer()

    if callback.message:
        await show_report_history(
            callback.message,
            callback.from_user.id,
        )


# ==============================
# СТАРТ
# ==============================

@dp.message(CommandStart())
async def start_handler(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)

    await message.answer(
        "VEXORYN ASSISTANT\n\n"
        "СИСТЕМА КОНТРОЛЯ ЦЕЛЕЙ 2027\n\n"
        "Работаем системно. Выполняем задачи и фиксируем результат.\n\n"
        "Выбери нужный раздел в меню ниже.",
        reply_markup=main_menu(),
    )


@dp.message(Command("help"))
async def help_handler(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)

    await message.answer(
        "ПОМОЩЬ\n\n"
        "Используй кнопки меню для управления ботом.\n\n"
        "Команды:\n"
        "/add категория | задача\n"
        "/tasks — показать задачи\n\n"
        "Категории: pentest, ege, english, vexoryn, finance\n\n"
        "Пример:\n"
        "/add pentest | Изучить основы Linux",
        reply_markup=main_menu(),
    )


# ==============================
# ДОБАВЛЕНИЕ ЗАДАЧИ
# ==============================

@dp.message(Command("add"))
async def add_handler(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)

    content = (message.text or "")[4:].strip()

    if "|" not in content:
        await message.answer(
            "Неверный формат.\n\n"
            "Используй:\n"
            "/add pentest | Изучить основы Linux"
        )
        return

    category, title = [
        part.strip() for part in content.split("|", 1)
    ]

    category = category.lower()

    if category not in CATEGORIES:
        await message.answer(
            "Неизвестная категория.\n"
            "Используй: pentest, ege, english, vexoryn, finance."
        )
        return

    if not title or len(title) > 200:
        await message.answer(
            "Название задачи должно содержать от 1 до 200 символов."
        )
        return

    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    task_id = await add_task(
        message.from_user.id,
        title,
        category,
        created_at,
    )

    await message.answer(
        f"✅ Задача #{task_id} сохранена.\n\n"
        f"Категория: {CATEGORIES[category]}\n"
        f"Задача: {title}",
        reply_markup=main_menu(),
    )


# ==============================
# ПОКАЗ ЗАДАЧ
# ==============================

async def show_tasks(message: Message, user_id: int):
    tasks = await get_tasks(user_id)

    if not tasks:
        await message.answer(
            "СПИСОК ЗАДАЧ ПУСТ\n\n"
            "Нажми «➕ Добавить задачу», чтобы создать первую задачу.",
            reply_markup=main_menu(),
        )
        return

    buttons = []
    lines = ["ТВОИ ЗАДАЧИ\n"]

    for task_id, title, category, completed in tasks:
        status = "✅" if completed else "⏳"
        category_name = CATEGORIES.get(category, category)

        lines.append(
            f"{status} #{task_id} [{category_name}] {title}"
        )

        task_buttons = []

        if not completed:
            task_buttons.append(
                InlineKeyboardButton(
                    text=f"✅ Выполнено #{task_id}",
                    callback_data=f"done:{task_id}",
                )
            )

        task_buttons.append(
            InlineKeyboardButton(
                text=f"🗑 Удалить #{task_id}",
                callback_data=f"delete:{task_id}",
            )
        )

        buttons.append(task_buttons)

    await message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@dp.message(Command("tasks"))
async def tasks_command(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)
        await show_tasks(message, message.from_user.id)


# ==============================
# КНОПКИ ГЛАВНОГО МЕНЮ
# ==============================

@dp.message(F.text == "📚 История отчётов")
async def menu_report_history(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)

    await show_report_history(
        message,
        message.from_user.id,
    )


@dp.message(F.text == "📅 Мой день")
async def menu_today(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)

    await message.answer(
        format_schedule_day(datetime.now().weekday()),
        reply_markup=main_menu(),
    )


@dp.message(F.text == "🎯 Мои цели")
async def menu_goals(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)

    await message.answer(
        "🎯 ЦЕЛИ 2027\n\n"
        "• Пентестинг — подготовка к стажировке.\n"
        "• ЕГЭ — 75+ баллов.\n"
        "• Английский — B1–B2.\n"
        "• VEXORYN AI — первые пользователи.\n"
        "• Финансы — накопить 100 000 ₽.",
        reply_markup=main_menu(),
    )


@dp.message(F.text == "📋 Мои задачи")
async def menu_tasks(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)
    await show_tasks(message, message.from_user.id)


@dp.message(F.text == "➕ Добавить задачу")
async def menu_add_task(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)

    await message.answer(
        "➕ ДОБАВЛЕНИЕ ЗАДАЧИ\n\n"
        "Выбери категорию:",
        reply_markup=category_menu(),
    )


@dp.message(F.text == "⏱ Учёт времени")
async def menu_study_time(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)

    await message.answer(
        "⏱ УЧЁТ УЧЕБНОГО ВРЕМЕНИ\n\n"
        "Выбери направление, которым занимался:",
        reply_markup=study_subject_menu(),
    )


@dp.message(F.text == "🧾 История времени")
async def menu_study_history(message: Message):
    if not message.from_user:
        return

    user_states.pop(message.from_user.id, None)
    await show_study_history(message, message.from_user.id)


# ==============================
# ПРОГРЕСС
# ==============================

@dp.message(F.text == "📊 Мой прогресс")
async def menu_progress(message: Message):
    if not message.from_user:
        return

    user_id = message.from_user.id
    user_states.pop(user_id, None)

    stats = await get_task_statistics(user_id)
    categories = await get_category_statistics(user_id)

    now = datetime.now().astimezone()
    today = now.date()

    tomorrow = today + timedelta(days=1)
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)

    month_start = today.replace(day=1)
    month_end = (
        month_start.replace(day=28) + timedelta(days=4)
    ).replace(day=1)

    today_study = await get_study_time_statistics(
        user_id, today.isoformat(), tomorrow.isoformat()
    )

    week_study = await get_study_time_statistics(
        user_id, week_start.isoformat(), week_end.isoformat()
    )

    month_study = await get_study_time_statistics(
        user_id, month_start.isoformat(), month_end.isoformat()
    )

    weekly = await get_weekly_statistics(
        user_id, week_start.isoformat(), week_end.isoformat()
    )

    def format_study_section(title, data):
        lines = [
            title,
            f"Всего: {format_duration(data['total_minutes'])}",
            "",
        ]

        for subject, name in STUDY_SUBJECTS.items():
            lines.append(
                f"• {name}: "
                f"{format_duration(data[subject]['minutes'])}"
            )

        return lines

    lines = [
        "📊 ТВОЙ ПРОГРЕСС",
        "",
        "━━ ОБЩАЯ СТАТИСТИКА ━━",
        "",
        f"Всего задач: {stats['total']}",
        f"Выполнено: {stats['completed']}",
        f"Осталось: {stats['pending']}",
        f"Выполнение: {stats['percentage']}%",
        "",
        "━━ ПО КАТЕГОРИЯМ ━━",
        "",
    ]

    if categories:
        for category, data in categories.items():
            category_name = CATEGORIES.get(category, category)

            lines.extend([
                f"📌 {category_name}",
                f"Выполнено: {data['completed']} / {data['total']}",
                f"Прогресс: {data['percentage']}%",
                "",
            ])
    else:
        lines.extend(["Пока нет задач.", ""])

    lines.extend(["━━ УЧЕБНОЕ ВРЕМЯ ━━", ""])

    lines.extend(format_study_section("📅 СЕГОДНЯ", today_study))
    lines.append("")
    lines.extend(format_study_section("📆 ЭТА НЕДЕЛЯ", week_study))
    lines.append("")
    lines.extend(format_study_section("🗓 ЭТОТ МЕСЯЦ", month_study))

    lines.extend([
        "",
        "━━ ТЕКУЩАЯ НЕДЕЛЯ ━━",
        "",
        f"Создано задач: {weekly['created']}",
        f"Выполнено задач: {weekly['completed']}",
        "",
        "Продолжай работать системно.",
    ])

    await message.answer(
        "\n".join(lines),
        reply_markup=main_menu(),
    )


# ==============================
# СОЗДАНИЕ ОТЧЁТА
# ==============================

@dp.message(F.text == "📝 Отчёт за день")
async def menu_report(message: Message):
    if not message.from_user:
        return

    user_id = message.from_user.id
    user_states.pop(user_id, None)

    report_date = datetime.now().astimezone().date().isoformat()

    stats = await get_daily_activity(
        user_id,
        report_date,
    )

    user_states[user_id] = {
        "step": "waiting_for_report_note",
        "report_date": report_date,
        "stats": stats,
        "notes": "",
    }

    await message.answer(
        "📝 СОЗДАНИЕ ОТЧЁТА\n\n"
        f"Дата: {report_date}\n\n"
        "Добавь короткую заметку о сегодняшнем дне.\n\n"
        "Например:\n"
        "• Что получилось изучить.\n"
        "• Какие задачи выполнил.\n"
        "• Что нужно улучшить завтра.\n\n"
        "Напиши заметку одним сообщением или нажми «Пропустить».\n\n"
        "Максимум 500 символов.",
        reply_markup=report_note_keyboard(),
    )


@dp.message(F.text == "🗓 Моё расписание")
async def menu_schedule(message: Message):
    if message.from_user:
        user_states.pop(message.from_user.id, None)

    await message.answer(
        format_week_schedule(),
        reply_markup=main_menu(),
    )


# ==============================
# ВЫБОР КАТЕГОРИИ ЗАДАЧИ
# ==============================

@dp.callback_query(F.data.startswith("category:"))
async def select_category(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    category = callback.data.split(":", 1)[1]

    if category not in CATEGORIES:
        await callback.answer(
            "Неизвестная категория.",
            show_alert=True,
        )
        return

    user_states[callback.from_user.id] = {
        "step": "waiting_for_task_title",
        "category": category,
    }

    await callback.answer()

    if callback.message:
        await callback.message.answer(
            f"Категория: {CATEGORIES[category]}\n\n"
            "Теперь отправь название задачи одним сообщением.\n"
            "Для отмены нажми любую кнопку главного меню."
        )


# ==============================
# ВЫБОР УЧЕБНОГО НАПРАВЛЕНИЯ
# ==============================

@dp.callback_query(F.data.startswith("study:"))
async def select_study_subject(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    subject = callback.data.split(":", 1)[1]
    user_id = callback.from_user.id

    if subject == "cancel":
        user_states.pop(user_id, None)
        await callback.answer("Учёт времени отменён.")

        if callback.message:
            await callback.message.edit_text(
                "❌ Ввод учебного времени отменён."
            )
        return

    if subject not in STUDY_SUBJECTS:
        await callback.answer(
            "Неизвестное направление.",
            show_alert=True,
        )
        return

    user_states[user_id] = {
        "step": "waiting_for_study_minutes",
        "subject": subject,
    }

    await callback.answer()

    if callback.message:
        await callback.message.answer(
            f"Направление: {STUDY_SUBJECTS[subject]}\n\n"
            "Сколько минут ты занимался?\n"
            "Например: 90\n\n"
            "Введи число от 1 до 720.\n"
            "Для отмены нажми любую кнопку главного меню."
        )


# ==============================
# УДАЛЕНИЕ УЧЕБНОЙ ЗАПИСИ
# ==============================

def study_delete_confirmation_keyboard(session_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да, удалить",
                    callback_data=f"study_delete_confirm:{session_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data=f"study_delete_cancel:{session_id}",
                ),
            ]
        ]
    )


@dp.callback_query(F.data.startswith("study_delete:"))
async def delete_study_session_handler(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        session_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер записи.",
            show_alert=True,
        )
        return

    sessions = await get_study_sessions(callback.from_user.id)

    session = next(
        (item for item in sessions if item[0] == session_id),
        None,
    )

    if not session:
        await callback.answer(
            "Запись не найдена.",
            show_alert=True,
        )
        return

    _, subject, minutes, session_date = session

    await callback.answer()

    if callback.message:
        await callback.message.answer(
            "⚠️ ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ\n\n"
            f"Запись #{session_id}\n"
            f"Дата: {session_date}\n"
            f"Направление: {STUDY_SUBJECTS.get(subject, subject)}\n"
            f"Время: {format_duration(minutes)}\n\n"
            "Ты действительно хочешь удалить эту запись?",
            reply_markup=study_delete_confirmation_keyboard(session_id),
        )


@dp.callback_query(F.data.startswith("study_delete_confirm:"))
async def confirm_study_delete(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        session_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер записи.",
            show_alert=True,
        )
        return

    deleted = await delete_study_session(
        session_id,
        callback.from_user.id,
    )

    if not deleted:
        await callback.answer(
            "Запись не найдена или уже удалена.",
            show_alert=True,
        )
        return

    await callback.answer("Запись удалена.")

    if callback.message:
        await callback.message.edit_text(
            f"🗑 Запись #{session_id} успешно удалена."
        )

        await show_study_history(
            callback.message,
            callback.from_user.id,
        )


@dp.callback_query(F.data.startswith("study_delete_cancel:"))
async def cancel_study_delete(callback: CallbackQuery):
    if not callback.from_user or not callback.message:
        await callback.answer()
        return

    await callback.answer("Удаление отменено.")

    await callback.message.edit_text(
        "❌ Удаление отменено. Запись сохранена."
    )

    await show_study_history(
        callback.message,
        callback.from_user.id,
    )


@dp.callback_query(F.data == "study_history_close")
async def close_study_history(callback: CallbackQuery):
    await callback.answer("История закрыта.")

    if callback.message:
        await callback.message.edit_text(
            "История учебного времени закрыта."
        )


# ==============================
# ОТМЕТКА ВЫПОЛНЕННЫХ ЗАДАЧ
# ==============================

@dp.callback_query(F.data.startswith("done:"))
async def done_handler(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        task_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер задачи.",
            show_alert=True,
        )
        return

    completed_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    task = await get_task_by_id(
        task_id,
        callback.from_user.id,
    )

    if not task:
        await callback.answer(
            "Задача не найдена.",
            show_alert=True,
        )
        return

    if task[3]:
        await callback.answer("Задача уже выполнена.")
        return

    await complete_task(
        task_id,
        callback.from_user.id,
        completed_at,
    )

    await callback.answer("Задача отмечена выполненной!")

    if callback.message:
        await show_tasks(
            callback.message,
            callback.from_user.id,
        )


# ==============================
# УДАЛЕНИЕ ЗАДАЧ
# ==============================

def delete_confirmation_keyboard(task_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да, удалить",
                    callback_data=f"delete_confirm:{task_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data=f"delete_cancel:{task_id}",
                ),
            ]
        ]
    )


@dp.callback_query(F.data.startswith("delete:"))
async def delete_request_handler(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        task_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер задачи.",
            show_alert=True,
        )
        return

    task = await get_task_by_id(
        task_id,
        callback.from_user.id,
    )

    if not task:
        await callback.answer(
            "Задача не найдена.",
            show_alert=True,
        )
        return

    await callback.answer()

    if callback.message:
        await callback.message.answer(
            "⚠️ УДАЛЕНИЕ ЗАДАЧИ\n\n"
            f"Задача #{task_id}:\n"
            f"{task[1]}\n\n"
            "Ты действительно хочешь удалить её?",
            reply_markup=delete_confirmation_keyboard(task_id),
        )


@dp.callback_query(F.data.startswith("delete_confirm:"))
async def delete_confirm_handler(callback: CallbackQuery):
    if not callback.from_user or not callback.data:
        await callback.answer()
        return

    try:
        task_id = int(callback.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await callback.answer(
            "Некорректный номер задачи.",
            show_alert=True,
        )
        return

    task = await get_task_by_id(
        task_id,
        callback.from_user.id,
    )

    if not task:
        await callback.answer(
            "Задача уже удалена или не найдена.",
            show_alert=True,
        )
        return

    deleted = await delete_task(
        task_id,
        callback.from_user.id,
    )

    if not deleted:
        await callback.answer(
            "Не удалось удалить задачу.",
            show_alert=True,
        )
        return

    await callback.answer("Задача удалена!")

    if callback.message:
        await callback.message.edit_text(
            f"🗑 Задача #{task_id} удалена."
        )

        await show_tasks(
            callback.message,
            callback.from_user.id,
        )


@dp.callback_query(F.data.startswith("delete_cancel:"))
async def delete_cancel_handler(callback: CallbackQuery):
    if not callback.from_user:
        await callback.answer()
        return

    await callback.answer("Удаление отменено.")

    if callback.message:
        await callback.message.edit_text(
            "❌ Удаление отменено. Задача осталась в списке."
        )

        await show_tasks(
            callback.message,
            callback.from_user.id,
        )


# ==============================
# ВВОД ДАННЫХ
# ==============================

@dp.message(F.text)
async def receive_user_input(message: Message):
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    state = user_states.get(user_id)

    if not state:
        return

    text = message.text.strip()

    if text in MENU_BUTTONS:
        user_states.pop(user_id, None)
        return

    # Заметка к ежедневному отчёту
    if state.get("step") == "waiting_for_report_note":
        if len(text) > 500:
            await message.answer(
                "❌ Заметка слишком длинная.\n"
                "Максимум — 500 символов. Сократи её и отправь снова."
            )
            return

        state["notes"] = text
        state["step"] = "report_preview"

        await show_report_preview(message, user_id)
        return

    # Ввод учебного времени
    if state.get("step") == "waiting_for_study_minutes":
        try:
            minutes = int(text)
        except ValueError:
            await message.answer(
                "❌ Нужно ввести целое число.\n"
                "Например: 90"
            )
            return

        if minutes < 1 or minutes > 720:
            await message.answer(
                "❌ Допустимое значение — от 1 до 720 минут."
            )
            return

        subject = state.get("subject")

        if subject not in STUDY_SUBJECTS:
            user_states.pop(user_id, None)

            await message.answer(
                "Не удалось определить направление. "
                "Начни учёт времени заново.",
                reply_markup=main_menu(),
            )
            return

        now = datetime.now().astimezone()
        session_date = now.date().isoformat()
        created_at = now.isoformat(timespec="seconds")

        await add_study_session(
            user_id,
            subject,
            minutes,
            session_date,
            created_at,
        )

        user_states.pop(user_id, None)

        await message.answer(
            "✅ УЧЕБНОЕ ВРЕМЯ СОХРАНЕНО\n\n"
            f"Направление: {STUDY_SUBJECTS[subject]}\n"
            f"Продолжительность: {format_duration(minutes)}\n\n"
            "Занятие добавлено в базу данных.",
            reply_markup=main_menu(),
        )
        return

    # Ввод названия задачи
    if state.get("step") == "waiting_for_task_title":
        title = text

        if not title or len(title) > 200:
            await message.answer(
                "Название задачи должно содержать от 1 до 200 символов."
            )
            return

        category = state.get("category")

        if category not in CATEGORIES:
            user_states.pop(user_id, None)

            await message.answer(
                "Не удалось определить категорию. "
                "Начни добавление задачи заново.",
                reply_markup=main_menu(),
            )
            return

        created_at = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        task_id = await add_task(
            user_id,
            title,
            category,
            created_at,
        )

        user_states.pop(user_id, None)

        await message.answer(
            "✅ ЗАДАЧА СОХРАНЕНА\n\n"
            f"Номер: #{task_id}\n"
            f"Категория: {CATEGORIES[category]}\n"
            f"Задача: {title}",
            reply_markup=main_menu(),
        )
        return


# ==============================
# ЗАПУСК БОТА
# ==============================

async def main():
    await init_db()

    print("VEXORYN Assistant запущен.")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
