
import aiosqlite

DB_NAME = "vexoryn.db"


# ==============================
# ИНИЦИАЛИЗАЦИЯ БАЗЫ ДАННЫХ
# ==============================

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:

        # Обычные задачи
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        # Ежедневные отчёты
        await db.execute("""
            CREATE TABLE IF NOT EXISTS daily_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                report_date TEXT NOT NULL,
                pentest_hours REAL DEFAULT 0,
                exam_hours REAL DEFAULT 0,
                english_minutes INTEGER DEFAULT 0,
                notes TEXT
            )
        """)

        # Выполнение задач из расписания
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedule_completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                schedule_date TEXT NOT NULL,
                day_index INTEGER NOT NULL,
                task_index INTEGER NOT NULL,
                completed INTEGER DEFAULT 0,
                completed_at TEXT,
                UNIQUE(user_id, schedule_date, task_index)
            )
        """)

        # Учёт времени обучения
        await db.execute("""
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                session_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        await db.commit()


# ==============================
# ОБЫЧНЫЕ ЗАДАЧИ
# ==============================

async def add_task(user_id, title, category, created_at):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            INSERT INTO tasks (
                user_id, title, category, created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (user_id, title, category, created_at)
        )

        await db.commit()
        return cursor.lastrowid


async def get_tasks(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT id, title, category, completed
            FROM tasks
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,)
        )

        return await cursor.fetchall()


async def complete_task(task_id, user_id, completed_at):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            UPDATE tasks
            SET completed = 1, completed_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (completed_at, task_id, user_id)
        )

        await db.commit()


async def get_task_by_id(task_id, user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT id, title, category, completed
            FROM tasks
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id)
        )

        return await cursor.fetchone()


async def get_completed_count(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE user_id = ? AND completed = 1
            """,
            (user_id,)
        )

        result = await cursor.fetchone()
        return result[0]


async def delete_task(task_id, user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            DELETE FROM tasks
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id)
        )

        await db.commit()
        return cursor.rowcount > 0


# ==============================
# ОБЩАЯ СТАТИСТИКА
# ==============================

async def get_task_statistics(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN completed = 0 THEN 1 ELSE 0 END)
            FROM tasks
            WHERE user_id = ?
            """,
            (user_id,)
        )

        result = await cursor.fetchone()

        total = result[0] or 0
        completed = result[1] or 0
        pending = result[2] or 0

        percentage = (
            round(completed / total * 100)
            if total > 0 else 0
        )

        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "percentage": percentage,
        }


# ==============================
# СТАТИСТИКА ПО КАТЕГОРИЯМ
# ==============================

async def get_category_statistics(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                category,
                COUNT(*),
                SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN completed = 0 THEN 1 ELSE 0 END)
            FROM tasks
            WHERE user_id = ?
            GROUP BY category
            ORDER BY category
            """,
            (user_id,)
        )

        results = await cursor.fetchall()
        statistics = {}

        for category, total, completed, pending in results:
            total = total or 0
            completed = completed or 0
            pending = pending or 0

            percentage = (
                round(completed / total * 100)
                if total > 0 else 0
            )

            statistics[category] = {
                "total": total,
                "completed": completed,
                "pending": pending,
                "percentage": percentage,
            }

        return statistics


# ==============================
# НЕДЕЛЬНАЯ СТАТИСТИКА ЗАДАЧ
# ==============================

async def get_weekly_statistics(
    user_id,
    week_start,
    week_end
):
    async with aiosqlite.connect(DB_NAME) as db:

        cursor = await db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE user_id = ?
            AND created_at >= ?
            AND created_at < ?
            """,
            (user_id, week_start, week_end)
        )

        created = (await cursor.fetchone())[0]

        cursor = await db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE user_id = ?
            AND completed = 1
            AND completed_at >= ?
            AND completed_at < ?
            """,
            (user_id, week_start, week_end)
        )

        completed = (await cursor.fetchone())[0]

        return {
            "created": created,
            "completed": completed,
        }


# ==============================
# РАСПИСАНИЕ
# ==============================

async def mark_schedule_task(
    user_id,
    schedule_date,
    day_index,
    task_index,
    completed_at
):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            INSERT INTO schedule_completions (
                user_id,
                schedule_date,
                day_index,
                task_index,
                completed,
                completed_at
            )
            VALUES (?, ?, ?, ?, 1, ?)
            ON CONFLICT(user_id, schedule_date, task_index)
            DO UPDATE SET
                completed = 1,
                completed_at = excluded.completed_at
            """,
            (
                user_id,
                schedule_date,
                day_index,
                task_index,
                completed_at
            )
        )

        await db.commit()


async def unmark_schedule_task(
    user_id,
    schedule_date,
    task_index
):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            UPDATE schedule_completions
            SET completed = 0,
                completed_at = NULL
            WHERE user_id = ?
            AND schedule_date = ?
            AND task_index = ?
            """,
            (user_id, schedule_date, task_index)
        )

        await db.commit()


async def get_schedule_completions(user_id, schedule_date):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT task_index, completed
            FROM schedule_completions
            WHERE user_id = ?
            AND schedule_date = ?
            """,
            (user_id, schedule_date)
        )

        return await cursor.fetchall()


async def get_schedule_progress(user_id, schedule_date):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END)
            FROM schedule_completions
            WHERE user_id = ?
            AND schedule_date = ?
            """,
            (user_id, schedule_date)
        )

        result = await cursor.fetchone()

        total = result[0] or 0
        completed = result[1] or 0

        return total, completed


# ==============================
# УЧЁТ ВРЕМЕНИ ОБУЧЕНИЯ
# ==============================

async def add_study_session(
    user_id,
    subject,
    minutes,
    session_date,
    created_at
):
    if not isinstance(minutes, int) or minutes <= 0:
        raise ValueError(
            "Время должно быть положительным целым числом"
        )

    allowed_subjects = {"pentest", "ege", "english"}

    if subject not in allowed_subjects:
        raise ValueError("Неизвестная категория обучения")

    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            INSERT INTO study_sessions (
                user_id,
                subject,
                minutes,
                session_date,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                subject,
                minutes,
                session_date,
                created_at
            )
        )

        await db.commit()
        return cursor.lastrowid


async def get_study_time_statistics(
    user_id,
    date_from,
    date_to
):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                subject,
                SUM(minutes),
                COUNT(*)
            FROM study_sessions
            WHERE user_id = ?
            AND session_date >= ?
            AND session_date < ?
            GROUP BY subject
            """,
            (user_id, date_from, date_to)
        )

        results = await cursor.fetchall()

        statistics = {
            "pentest": {"minutes": 0, "sessions": 0},
            "ege": {"minutes": 0, "sessions": 0},
            "english": {"minutes": 0, "sessions": 0},
        }

        for subject, minutes, sessions in results:
            if subject in statistics:
                statistics[subject] = {
                    "minutes": minutes or 0,
                    "sessions": sessions or 0,
                }

        statistics["total_minutes"] = sum(
            item["minutes"]
            for item in statistics.values()
        )

        return statistics


# ==============================
# УПРАВЛЕНИЕ УЧЕБНЫМИ ЗАПИСЯМИ
# ==============================

async def get_study_sessions(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT id, subject, minutes, session_date
            FROM study_sessions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 30
            """,
            (user_id,)
        )

        return await cursor.fetchall()


async def delete_study_session(session_id, user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            DELETE FROM study_sessions
            WHERE id = ? AND user_id = ?
            """,
            (session_id, user_id)
        )

        await db.commit()
        return cursor.rowcount > 0


# ==============================
# ЕЖЕДНЕВНЫЕ ОТЧЁТЫ
# ==============================

async def get_daily_activity(user_id, report_date):
    async with aiosqlite.connect(DB_NAME) as db:

        # Задачи, созданные за выбранный день
        cursor = await db.execute(
            """
            SELECT
                COUNT(*),
                SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN completed = 0 THEN 1 ELSE 0 END)
            FROM tasks
            WHERE user_id = ?
            AND date(created_at) = ?
            """,
            (user_id, report_date)
        )

        created, completed, pending = await cursor.fetchone()

        created = created or 0
        completed = completed or 0
        pending = pending or 0

        percentage = (
            round(completed / created * 100)
            if created > 0 else 0
        )

        # Все задачи, завершённые за выбранный день
        cursor = await db.execute(
            """
            SELECT COUNT(*)
            FROM tasks
            WHERE user_id = ?
            AND completed = 1
            AND date(completed_at) = ?
            """,
            (user_id, report_date)
        )

        completed_today = (await cursor.fetchone())[0]

        # Время обучения за выбранный день
        cursor = await db.execute(
            """
            SELECT
                subject,
                SUM(minutes),
                COUNT(*)
            FROM study_sessions
            WHERE user_id = ?
            AND session_date = ?
            GROUP BY subject
            """,
            (user_id, report_date)
        )

        results = await cursor.fetchall()

        study = {
            "pentest": {"minutes": 0, "sessions": 0},
            "ege": {"minutes": 0, "sessions": 0},
            "english": {"minutes": 0, "sessions": 0},
        }

        for subject, minutes, sessions in results:
            if subject in study:
                study[subject] = {
                    "minutes": minutes or 0,
                    "sessions": sessions or 0,
                }

        total_minutes = sum(
            item["minutes"] for item in study.values()
        )

        return {
            "created": created,
            "completed": completed,
            "pending": pending,
            "completed_today": completed_today,
            "percentage": percentage,
            "pentest_minutes": study["pentest"]["minutes"],
            "ege_minutes": study["ege"]["minutes"],
            "english_minutes": study["english"]["minutes"],
            "total_minutes": total_minutes,
        }


async def save_daily_report(
    user_id,
    report_date,
    pentest_hours,
    exam_hours,
    english_minutes,
    notes
):
    async with aiosqlite.connect(DB_NAME) as db:

        # Удаляем предыдущий отчёт за эту дату
        # и сохраняем новый в рамках одной транзакции
        await db.execute(
            """
            DELETE FROM daily_reports
            WHERE user_id = ?
            AND report_date = ?
            """,
            (user_id, report_date)
        )

        cursor = await db.execute(
            """
            INSERT INTO daily_reports (
                user_id,
                report_date,
                pentest_hours,
                exam_hours,
                english_minutes,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                report_date,
                pentest_hours,
                exam_hours,
                english_minutes,
                notes
            )
        )

        await db.commit()
        return cursor.lastrowid


async def get_daily_reports(user_id, limit=10):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                id,
                report_date,
                pentest_hours,
                exam_hours,
                english_minutes,
                notes
            FROM daily_reports
            WHERE user_id = ?
            ORDER BY report_date DESC, id DESC
            LIMIT ?
            """,
            (user_id, limit)
        )

        return await cursor.fetchall()


async def get_daily_report(user_id, report_date):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """
            SELECT
                id,
                report_date,
                pentest_hours,
                exam_hours,
                english_minutes,
                notes
            FROM daily_reports
            WHERE user_id = ?
            AND report_date = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, report_date)
        )

        return await cursor.fetchone()
