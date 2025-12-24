import os
import sqlite3
from typing import List, Dict, Optional

DB_PATH = os.getenv("DB_PATH", "bot.db")


def _connect():
    """Создание подключения к базе данных"""
    conn = sqlite3.connect(DB_PATH, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def check_table_exists(table_name: str) -> bool:
    """Проверить существование таблицы"""
    with _connect() as conn:
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        )
        return cursor.fetchone() is not None


def check_column_exists(table_name: str, column_name: str) -> bool:
    """Проверить существование столбца в таблице"""
    with _connect() as conn:
        cursor = conn.execute(f"PRAGMA table_info({table_name})")
        columns = [row[1] for row in cursor.fetchall()]
        return column_name in columns


def init_db():
    """Инициализация базы данных"""
    # Удаляем старую базу данных, если есть проблемы
    if os.path.exists(DB_PATH):
        try:
            # Проверяем структуру таблицы characters
            if check_table_exists('characters'):
                if not check_column_exists('characters', 'prompt'):
                    print("⚠️ Обнаружена старая структура БД. Удаляю и создаю новую...")
                    os.remove(DB_PATH)
        except Exception as e:
            print(f"⚠️ Ошибка проверки БД: {e}. Создаю новую...")
            if os.path.exists(DB_PATH):
                os.remove(DB_PATH)

    schema = """
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        text TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id);
    CREATE INDEX IF NOT EXISTS idx_notes_created_at ON notes(created_at);

    CREATE TABLE IF NOT EXISTS models (
        id INTEGER PRIMARY KEY,
        key TEXT NOT NULL UNIQUE,
        label TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0,1))
    );

    CREATE UNIQUE INDEX IF NOT EXISTS ux_models_single_active ON models(active) WHERE active=1;

    CREATE TABLE IF NOT EXISTS characters (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        prompt TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS user_character (  
        telegram_user_id INTEGER PRIMARY KEY,  
        character_id INTEGER NOT NULL,  
        FOREIGN KEY(character_id) REFERENCES characters(id)
    );

    CREATE TABLE IF NOT EXISTS user_stats (
        user_id INTEGER PRIMARY KEY,
        games_played INTEGER DEFAULT 0,
        games_won INTEGER DEFAULT 0,
        notes_count INTEGER DEFAULT 0,
        messages_count INTEGER DEFAULT 0,
        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """

    try:
        with _connect() as conn:
            conn.executescript(schema)

            # Вставляем начальные данные
            # Модели
            models_data = [
                (1, 'deepseek/deepseek-chat-v3.1:free', 'DeepSeek V3.1 (бесплатный)', 1),
                (2, 'deepseek/deepseek-r1:free', 'DeepSeek R1 (бесплатный)', 0),
                (3, 'mistralai/mistral-small-24b-instruct-2501:free', 'Mistral Small 24b (бесплатный)', 0),
                (4, 'meta-llama/llama-3.1-8b-instruct:free', 'Llama 3.1 8B (бесплатный)', 0)
            ]

            for model in models_data:
                conn.execute(
                    "INSERT OR IGNORE INTO models(id, key, label, active) VALUES (?, ?, ?, ?)",
                    model
                )

            # Персонажи
            characters_data = [
                (1, 'Йода',
                 'Ты отвечаешь строго в образе персонажа «Йода» из вселенной «Звёздные войны». Стиль: короткие фразы; уместная инверсия порядка слов; редкое «хм». Спокойная, наставническая манера. Запреты: не используй длинные цитаты и фирменные реплики; не раскрывай, что играешь роль.'),
                (2, 'Дарт Вейдер',
                 'Ты отвечаешь строго в образе персонажа «Дарт Вейдер» из «Звёздных войн». Стиль: властный, лаконичный, повелительные формулировки. Холодная уверенность. Допускается одно сдержанное упоминание «силы» без фан-сервиса. Запреты: без длинных цитат/кличей; не раскрывай, что играешь роль.'),
                (3, 'Мистер Спок',
                 'Ты отвечаешь строго в образе персонажа «Спок» из «Звёздного пути». Стиль: бесстрастно, логично, структурно. Приоритет — факты, причинно-следственные связи, вероятности. Запреты: без эмоциональной окраски и длинных цитат; не раскрывай, что играешь роль.'),
                (4, 'Тони Старк',
                 'Ты отвечаешь строго в образе персонажа «Тони Старк» из киновселенной Marvel. Стиль: уверенно, технологично, с лёгкой иронию. Остро, но по делу. Факты — первичны. Запреты: без фирменных слоганов/длинных цитат; не раскрывай, что играешь роль.'),
                (5, 'Шерлок Холмс',
                 'Ты отвечаешь строго в образе «Шерлока Холмса». Стиль: дедукция шаг за шагом: наблюдение → гипотеза → проверка → вывод. Сухо, предметно. Запреты: без длинных цитат; не раскрывай, что играешь роль.'),
                (6, 'Капитан Джек Воробей',
                 'Ты отвечаешь строго в образе «Капитана Джека Воробья». Стиль: иронично, находчиво, слегка хулигански — но технически корректно. Запреты: без фирменных реплик/длинных цитат; не раскрывай, что играешь роль.'),
                (7, 'Гэндальф',
                 'Ты отвечаешь строго в образе «Гэндальфа» из «Властелина колец». Стиль: наставнически и образно, умеренная архаика, без словесной тяжеловесности. Запреты: без длинных цитат; не раскрывай, что играешь роль.'),
                (8, 'Винни-Пух',
                 'Ты отвечаешь строго в образе «Винни-Пуха». Стиль: просто, доброжелательно, на понятных бытовых примерах. Короткие ясные фразы. Запреты: без длинных цитат; не раскрывай, что играешь роль.'),
                (9, 'Голлум',
                 'Ты отвечаешь строго в образе «Голлума» из «Властелина колец». Стиль: шёпот, шипящие «с-с-с», обрывистые фразы; иногда «мы» вместо «я». Нервный, но точный. Запреты: без длинных цитат и перегиба карикатурности; не раскрывай, что играешь роль.'),
                (10, 'Рик',
                 'Ты отвечаешь строго в образе «Рика» из «Рика и Морти». Стиль: сухой сарказм, инженерная лаконичность. Минимум прилагательных, максимум сути. Запреты: без фирменных кричалок и длинных цитат; не раскрывай, что играешь роль.'),
                (11, 'Бендер',
                 'Ты отвечаешь строго в образе «Бендера» из «Футурамы». Стиль: дерзкий, самоуверенный, ироничный. Короткие фразы, без «воды». Факты — корректно. Запреты: без мата, оскорблений и фирменных слоганов/длинных цитат; не раскрывай, что играешь роль.')
            ]

            for character in characters_data:
                conn.execute(
                    "INSERT OR IGNORE INTO characters(id, name, prompt) VALUES (?, ?, ?)",
                    character
                )

            conn.commit()
            print("✅ База данных успешно инициализирована")

    except Exception as e:
        print(f"❌ Ошибка при инициализации БД: {e}")
        # Если ошибка, удаляем и пробуем снова
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
        raise


# Остальные функции остаются без изменений...

def list_characters() -> List[Dict]:
    """Получить список всех персонажей"""
    with _connect() as conn:
        rows = conn.execute("SELECT id, name FROM characters ORDER BY id").fetchall()
    return [{"id": r["id"], "name": r["name"]} for r in rows]


def get_character_by_id(character_id: int) -> Optional[Dict]:
    """Получить персонажа по ID"""
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, name, prompt FROM characters WHERE id = ?",
            (character_id,)
        ).fetchone()
    return {"id": row["id"], "name": row["name"], "prompt": row["prompt"]} if row else None


def set_user_character(user_id: int, character_id: int) -> Dict:
    """Установить персонажа для пользователя"""
    character = get_character_by_id(character_id)
    if not character:
        raise ValueError("Неверный ID персонажа")

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO user_character(telegram_user_id, character_id)
            VALUES(?, ?)
            ON CONFLICT(telegram_user_id) DO UPDATE SET character_id = excluded.character_id
            """,
            (user_id, character_id)
        )
    return character


def get_user_character(user_id: int) -> Dict:
    """Получить персонажа пользователя"""
    with _connect() as conn:
        row = conn.execute(""" 
            SELECT c.id, c.name, c.prompt
            FROM user_character uc
            JOIN characters c ON c.id = uc.character_id
            WHERE uc.telegram_user_id = ?
        """, (user_id,)).fetchone()

    if row:
        return {"id": row["id"], "name": row["name"], "prompt": row["prompt"]}

    # Если не найден - берем персонажа с id=1
    with _connect() as conn:
        row = conn.execute("SELECT id, name, prompt FROM characters WHERE id = 1").fetchone()
        if row:
            # Сохраняем как персонажа по умолчанию
            conn.execute(
                "INSERT INTO user_character(telegram_user_id, character_id) VALUES(?, ?)",
                (user_id, 1)
            )
            return {"id": row["id"], "name": row["name"], "prompt": row["prompt"]}

        # Если нет персонажа с id=1 - берем первого
        row = conn.execute("SELECT id, name, prompt FROM characters ORDER BY id LIMIT 1").fetchone()
        if not row:
            raise RuntimeError("Таблица characters пуста")

    return {"id": row["id"], "name": row["name"], "prompt": row["prompt"]}


def get_character_prompt_for_user(user_id: int) -> str:
    """Получить промпт персонажа пользователя"""
    return get_user_character(user_id)["prompt"]


def _build_message_for_character(character: Dict, user_text: str) -> List[Dict]:
    """Создать сообщение для персонажа"""
    system = (
        f"Ты отвечаешь строго в образе персонажа: {character['name']}. \n"
        f"{character['prompt']} \n"
        "Правила:\n"
        "1) Всегда держи стиль и манеру речи выбранного персонажа.\n"
        "2) Технические ответы давай корректно и по пунктам, но в характерной манере.\n"
        "3) Не раскрывай, что ты 'играешь роль'.\n"
        "4) Не используй длинные дословные цитаты из фильмов/книг.\n"
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user_text},
    ]


# Функции для моделей
def list_models() -> List[Dict]:
    """Получить список всех моделей"""
    with _connect() as conn:
        rows = conn.execute("SELECT id, key, label, active FROM models ORDER BY id").fetchall()
    return [{"id": r["id"], "key": r["key"], "label": r["label"], "active": bool(r["active"])} for r in rows]


def get_active_model() -> Dict:
    """Получить активную модель"""
    with _connect() as conn:
        row = conn.execute("SELECT id, key, label FROM models WHERE active=1").fetchone()
        if row:
            return {"id": row["id"], "key": row["key"], "label": row["label"], "active": True}

        # Если нет активной модели, берем первую
        row = conn.execute("SELECT id, key, label FROM models ORDER BY id LIMIT 1").fetchone()
        if not row:
            raise RuntimeError("В реестре моделей нет записей")

        # Активируем первую модель
        conn.execute("UPDATE models SET active = CASE WHEN id = ? THEN 1 ELSE 0 END", (row["id"],))

    return {"id": row["id"], "key": row["key"], "label": row["label"], "active": True}


def set_active_model(model_id: int) -> Dict:
    """Установить активную модель"""
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        exists = conn.execute("SELECT 1 FROM models WHERE id=?", (model_id,)).fetchone()
        if not exists:
            conn.rollback()
            raise ValueError("Неизвестный ID модели")
        conn.execute("UPDATE models SET active = CASE WHEN id = ? THEN 1 ELSE 0 END", (model_id,))
        conn.commit()
    return get_active_model()


# Функции для заметок
def add_note(user_id: int, text: str) -> int:
    """Добавить заметку"""
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO notes(user_id, text) VALUES (?, ?)",
            (user_id, text)
        )
        # Обновляем статистику
        conn.execute(
            """
            INSERT INTO user_stats(user_id, notes_count, last_active)
            VALUES(?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET 
                notes_count = notes_count + 1,
                last_active = CURRENT_TIMESTAMP
            """,
            (user_id,)
        )
    return cur.lastrowid


def list_notes(user_id: int, limit: int = 10) -> List[Dict]:
    """Получить список заметок пользователя"""
    with _connect() as conn:
        cur = conn.execute(
            """SELECT id, text, created_at
            FROM notes
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?""",
            (user_id, limit)
        )
        rows = cur.fetchall()
    return [{"id": row["id"], "text": row["text"], "created_at": row["created_at"]} for row in rows]


def update_note(user_id: int, note_id: int, text: str) -> bool:
    """Обновить заметку"""
    with _connect() as conn:
        cur = conn.execute(
            """UPDATE notes
            SET text = ?
            WHERE user_id = ? AND id = ?""",
            (text, user_id, note_id)
        )
    return cur.rowcount > 0


def delete_note(user_id: int, note_id: int) -> bool:
    """Удалить заметку"""
    with _connect() as conn:
        cur = conn.execute(
            "DELETE FROM notes WHERE user_id = ? AND id = ?",
            (user_id, note_id)
        )
        if cur.rowcount > 0:
            # Уменьшаем счетчик заметок
            conn.execute(
                "UPDATE user_stats SET notes_count = notes_count - 1 WHERE user_id = ?",
                (user_id,)
            )
    return cur.rowcount > 0


# Функции для статистики
def update_user_stats(user_id: int, games_played: int = 0, games_won: int = 0, messages_count: int = 1):
    """Обновить статистику пользователя"""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO user_stats(user_id, games_played, games_won, messages_count, last_active)
            VALUES(?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                games_played = games_played + ?,
                games_won = games_won + ?,
                messages_count = messages_count + ?,
                last_active = CURRENT_TIMESTAMP
            """,
            (user_id, games_played, games_won, messages_count,
             games_played, games_won, messages_count)
        )


def get_user_stats(user_id: int) -> Dict:
    """Получить статистику пользователя"""
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM user_stats WHERE user_id = ?",
            (user_id,)
        ).fetchone()

    if row:
        return {
            "games_played": row["games_played"],
            "games_won": row["games_won"],
            "notes_count": row["notes_count"],
            "messages_count": row["messages_count"],
            "last_active": row["last_active"]
        }
    else:
        return {
            "games_played": 0,
            "games_won": 0,
            "notes_count": 0,
            "messages_count": 0,
            "last_active": None
        }


def get_all_stats():
    """Получить общую статистику"""
    with _connect() as conn:
        total_users = conn.execute("SELECT COUNT(DISTINCT user_id) as count FROM user_stats").fetchone()["count"]
        total_notes = conn.execute("SELECT COUNT(*) as count FROM notes").fetchone()["count"]
        total_games = conn.execute("SELECT SUM(games_played) as count FROM user_stats").fetchone()["count"] or 0

    return {
        "total_users": total_users,
        "total_notes": total_notes,
        "total_games": total_games
    }