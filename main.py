import os
import logging
import random
import datetime
import math
from typing import List, Dict
from dotenv import load_dotenv
from telebot import TeleBot, formatting, types
import db
import requests
from io import BytesIO
import qrcode
from PIL import Image, ImageDraw, ImageFont

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Загрузка переменных окружения
load_dotenv()
TOKEN = os.getenv("TOKEN")

if not TOKEN:
    logger.error("❌ Токен не найден в .env файле")
    print("=" * 60)
    print("Создайте файл .env со следующим содержимым:")
    print("TOKEN=ваш_токен_бота_здесь")
    print("=" * 60)
    exit(1)

# Инициализация бота
bot = TeleBot(TOKEN)

# Инициализация базы данных
try:
    db.init_db()
    logger.info("✅ База данных инициализирована")
except Exception as e:
    logger.error(f"❌ Ошибка инициализации БД: {e}")
    exit(1)

# Глобальные переменные для игр
active_games = {}
user_states = {}


# ============= ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ =============

def parse_numbers(text: str) -> List[int]:
    """Извлечь числа из текста"""
    numbers = []
    for word in text.split():
        word = word.strip(',.;!?')
        if word.isdigit() or (word.startswith('-') and word[1:].isdigit()):
            numbers.append(int(word))
    return numbers


def get_user_name(user: types.User) -> str:
    """Получить имя пользователя"""
    if user.username:
        return f"@{user.username}"
    elif user.first_name:
        return user.first_name + (f" {user.last_name}" if user.last_name else "")
    return "Пользователь"


def create_qr_code(text: str) -> BytesIO:
    """Создать QR-код"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(text)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    bio = BytesIO()
    img.save(bio, 'PNG')
    bio.seek(0)
    return bio


def get_daily_quote() -> Dict[str, str]:
    """Получить цитату дня"""
    quotes = [
        {"text": "Путь в тысячу ли начинается с первого шага.", "author": "Лао-цзы"},
        {"text": "Будь тем изменением, которое хочешь видеть в мире.", "author": "Махатма Ганди"},
        {"text": "Единственный способ делать великие дела — любить то, что делаешь.", "author": "Стив Джобс"},
        {"text": "Успех — это способность идти от поражения к поражению, не теряя энтузиазма.",
         "author": "Уинстон Черчилль"},
        {"text": "Мечтай так, как будто будешь жить вечно. Живи так, как будто умрешь сегодня.",
         "author": "Джеймс Дин"},
    ]
    return random.choice(quotes)


def get_fun_fact() -> str:
    """Получить интересный факт"""
    facts = [
        "🐝 Пчелы могут распознавать человеческие лица!",
        "🌌 Млечный Путь весит около 1.5 триллионов масс Солнца.",
        "🧠 Человеческий мозг генерирует около 23 ватт энергии.",
        "🐙 У осьминога три сердца и голубая кровь.",
        "🌳 Одно дерево производит около 100 кубических метров кислорода в год.",
    ]
    return random.choice(facts)


def get_joke() -> str:
    """Получить шутку"""
    jokes = [
        "Почему программисты путают Хэллоуин и Рождество?\nПотому что Oct 31 == Dec 25!",
        "Как назвать программиста, который боится женщин?\nГитлер.",
        "Почему Java-программисты носят очки?\nПотому что они не C#!",
        "Сколько программистов нужно, чтобы вкрутить лампочку?\nНи одного, это hardware проблема!",
        "Почему Python-разработчики такие худые?\nПотому что они постоянно на диете из змей!",
    ]
    return random.choice(jokes)


# ============= КЛАВИАТУРЫ =============

def create_main_keyboard():
    """Создать основную клавиатуру"""
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    buttons = [
        "🎮 Игры",
        "📝 Заметки",
        "🤖 Персонажи",
        "🧮 Калькулятор",
        "🌤 Погода",
        "⏰ Время",
        "📊 Статистика",
        "ℹ️ Помощь"
    ]

    keyboard.add(*buttons[:4])
    keyboard.add(*buttons[4:])

    return keyboard


def create_games_keyboard():
    """Создать клавиатуру игр"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    games = [
        ("🎯 Угадай число", "game_guess"),
        ("✂️ КНБ", "game_rps"),
        ("🎲 Кости", "game_dice"),
        ("🧠 Викторина", "game_quiz"),
    ]

    for text, callback in games:
        keyboard.add(types.InlineKeyboardButton(text, callback_data=callback))

    keyboard.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_main"))

    return keyboard


def create_characters_keyboard():
    """Создать клавиатуру персонажей"""
    characters = db.list_characters()
    keyboard = types.InlineKeyboardMarkup(row_width=2)

    for char in characters[:6]:  # Показываем первые 6
        keyboard.add(
            types.InlineKeyboardButton(
                char['name'],
                callback_data=f"char_{char['id']}"
            )
        )

    if len(characters) > 6:
        keyboard.add(
            types.InlineKeyboardButton("➡️ Еще...", callback_data="char_more")
        )

    keyboard.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_main"))

    return keyboard


def create_notes_keyboard(user_id: int):
    """Создать клавиатуру для заметок"""
    notes = db.list_notes(user_id, limit=5)
    keyboard = types.InlineKeyboardMarkup()

    for note in notes:
        text_preview = note['text'][:20] + "..." if len(note['text']) > 20 else note['text']
        keyboard.add(
            types.InlineKeyboardButton(
                f"📝 {text_preview}",
                callback_data=f"note_{note['id']}"
            )
        )

    keyboard.add(
        types.InlineKeyboardButton("➕ Новая заметка", callback_data="note_new"),
        types.InlineKeyboardButton("📋 Все заметки", callback_data="note_all")
    )
    keyboard.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_main"))

    return keyboard


# ============= ОСНОВНЫЕ КОМАНДЫ =============

@bot.message_handler(commands=['start'])
def start_command(message: types.Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id

    # Обновляем статистику
    db.update_user_stats(user_id, messages_count=1)

    welcome_text = formatting.format_text(
        formatting.hbold("🤖 Добро пожаловать в Умного Бота!"),
        "",
        f"Привет, {get_user_name(message.from_user)}! 👋",
        "",
        "Я — ваш персональный помощник с множеством функций:",
        "",
        "🎮 " + formatting.hbold("Игры") + " — увлекательные развлечения",
        "📝 " + formatting.hbold("Заметки") + " — ваши личные записи",
        "🤖 " + formatting.hbold("Персонажи") + " — общение в разных стилях",
        "🧮 " + formatting.hbold("Инструменты") + " — полезные утилиты",
        "",
        "👇 Используйте кнопки ниже или команду /help"
    )

    bot.send_message(
        message.chat.id,
        welcome_text,
        parse_mode='HTML',
        reply_markup=create_main_keyboard()
    )


@bot.message_handler(commands=['help'])
def help_command(message: types.Message):
    """Обработчик команды /help"""
    help_text = formatting.format_text(
        formatting.hbold("📚 Помощь по командам"),
        "",
        formatting.hunderline("Основные команды:"),
        "/start - Начать работу",
        "/help - Эта справка",
        "/menu - Главное меню",
        "/about - О боте",
        "",
        formatting.hunderline("Игры:"),
        "/game - Выбрать игру",
        "/play - Быстрый старт игры",
        "",
        formatting.hunderline("Заметки:"),
        "/notes - Мои заметки",
        "/addnote [текст] - Добавить заметку",
        "/delnote [id] - Удалить заметку",
        "",
        formatting.hunderline("Персонажи:"),
        "/characters - Список персонажей",
        "/mycharacter - Мой персонаж",
        "/setcharacter [id] - Выбрать персонажа",
        "",
        formatting.hunderline("Инструменты:"),
        "/calc [выражение] - Калькулятор",
        "/time - Текущее время",
        "/weather - Погода в Москве",
        "/quote - Цитата дня",
        "/fact - Факт дня",
        "/joke - Шутка",
        "/qr [текст] - QR-код",
        "",
        formatting.hunderline("Статистика:"),
        "/stats - Моя статистика",
        "/profile - Мой профиль",
        "/top - Топ игроков",
        "",
        formatting.hunderline("Настройки:"),
        "/settings - Настройки",
        "",
        "💡 Используйте кнопки для быстрого доступа!"
    )

    bot.send_message(message.chat.id, help_text, parse_mode='HTML')


@bot.message_handler(commands=['about'])
def about_command(message: types.Message):
    """Обработчик команды /about"""
    about_text = formatting.format_text(
        formatting.hbold("ℹ️ О боте"),
        "",
        "🤖 Название: Умный Telegram Бот",
        "👨‍💻 Разработчик: Bahara Abdullahi",
        "📅 Версия: 2.0",
        "🎯 Цель: Универсальный помощник",
        "",
        formatting.hunderline("Возможности:"),
        "• 4 различные игры",
        "• Система заметок",
        "• 11 AI-персонажей",
        "• Полезные инструменты",
        "• Статистика и профили",
        "",
        formatting.hunderline("Технологии:"),
        "• Python 3.12",
        "• pyTelegramBotAPI",
        "• SQLite3",
        "• Модульная архитектура",
        "",
        formatting.hitalic("Сделано с ❤️ для пользователей!")
    )

    bot.send_message(message.chat.id, about_text, parse_mode='HTML')


@bot.message_handler(commands=['menu'])
def menu_command(message: types.Message):
    """Показать главное меню"""
    menu_text = formatting.format_text(
        formatting.hbold("📱 Главное меню"),
        "",
        "Выберите нужный раздел:"
    )

    bot.send_message(
        message.chat.id,
        menu_text,
        parse_mode='HTML',
        reply_markup=create_main_keyboard()
    )


# ============= КОМАНДЫ ИГР =============

@bot.message_handler(commands=['game', 'play'])
def game_command(message: types.Message):
    """Обработчик команд игр"""
    bot.send_message(
        message.chat.id,
        "🎮 Выберите игру:",
        reply_markup=create_games_keyboard()
    )


@bot.message_handler(commands=['guess'])
def guess_game_command(message: types.Message):
    """Начать игру 'Угадай число'"""
    user_id = message.from_user.id

    # Создаем новую игру
    active_games[user_id] = {
        'type': 'guess',
        'number': random.randint(1, 100),
        'attempts': 0,
        'max_attempts': 7
    }

    bot.send_message(
        message.chat.id,
        "🎯 Игра 'Угадай число'!\n"
        "Я загадал число от 1 до 100.\n"
        "У вас есть 7 попыток.\n"
        "Введите число:"
    )


@bot.message_handler(func=lambda m: m.from_user.id in active_games and active_games[m.from_user.id]['type'] == 'guess')
def handle_guess_game(message: types.Message):
    """Обработчик игры 'Угадай число'"""
    user_id = message.from_user.id
    game = active_games[user_id]

    try:
        guess = int(message.text)

        if guess < 1 or guess > 100:
            bot.reply_to(message, "⚠️ Введите число от 1 до 100!")
            return

        game['attempts'] += 1
        attempts_left = game['max_attempts'] - game['attempts']

        if guess == game['number']:
            # Победа
            bot.reply_to(
                message,
                f"🎉 Поздравляю! Вы угадали число {game['number']} "
                f"за {game['attempts']} попыток!"
            )

            # Обновляем статистику
            db.update_user_stats(user_id, games_played=1, games_won=1)
            del active_games[user_id]

        elif game['attempts'] >= game['max_attempts']:
            # Проигрыш
            bot.reply_to(
                message,
                f"💀 Игра окончена! Загаданное число было: {game['number']}"
            )

            # Обновляем статистику
            db.update_user_stats(user_id, games_played=1)
            del active_games[user_id]

        elif guess < game['number']:
            bot.reply_to(
                message,
                f"📈 Больше! Осталось попыток: {attempts_left}"
            )
        else:
            bot.reply_to(
                message,
                f"📉 Меньше! Осталось попыток: {attempts_left}"
            )

    except ValueError:
        bot.reply_to(message, "⚠️ Пожалуйста, введите целое число!")


# Игра "Камень-Ножницы-Бумага"
class RPSGame:
    choices = ["✊ Камень", "✋ Бумага", "✌️ Ножницы"]
    rules = {
        "✊ Камень": "✌️ Ножницы",
        "✋ Бумага": "✊ Камень",
        "✌️ Ножницы": "✋ Бумага"
    }

    def __init__(self, user_id):
        self.user_id = user_id
        self.user_score = 0
        self.bot_score = 0
        self.rounds_played = 0
        self.max_rounds = 3

    def play_round(self, user_choice: str) -> tuple:
        self.rounds_played += 1
        bot_choice = random.choice(self.choices)

        if user_choice == bot_choice:
            result = "🤝 Ничья!"
        elif self.rules[user_choice] == bot_choice:
            result = "🎉 Вы выиграли раунд!"
            self.user_score += 1
        else:
            result = "😢 Бот выиграл раунд!"
            self.bot_score += 1

        return bot_choice, result


@bot.message_handler(commands=['rps'])
def rps_game_command(message: types.Message):
    """Начать игру 'Камень-Ножницы-Бумага'"""
    user_id = message.from_user.id
    active_games[user_id] = RPSGame(user_id)

    keyboard = types.InlineKeyboardMarkup(row_width=3)
    keyboard.add(
        types.InlineKeyboardButton("✊ Камень", callback_data="rps_rock"),
        types.InlineKeyboardButton("✋ Бумага", callback_data="rps_paper"),
        types.InlineKeyboardButton("✌️ Ножницы", callback_data="rps_scissors")
    )

    bot.send_message(
        message.chat.id,
        "✂️ Игра 'Камень-Ножницы-Бумага'!\n"
        f"Играем до 3 побед.\n"
        "Выберите ваш ход:",
        reply_markup=keyboard
    )


@bot.message_handler(commands=['dice'])
def dice_command(message: types.Message):
    """Бросить кости"""
    dice1 = random.randint(1, 6)
    dice2 = random.randint(1, 6)
    total = dice1 + dice2

    dice_emojis = {
        1: "⚀", 2: "⚁", 3: "⚂",
        4: "⚃", 5: "⚄", 6: "⚅"
    }

    result = formatting.format_text(
        formatting.hbold("🎲 Бросок костей"),
        "",
        f"Кость 1: {dice_emojis[dice1]} ({dice1})",
        f"Кость 2: {dice_emojis[dice2]} ({dice2})",
        "",
        f"📊 Сумма: {total}",
        "",
        formatting.hitalic("Удачи в следующий раз!")
    )

    bot.reply_to(message, result, parse_mode='HTML')

    # Обновляем статистику
    db.update_user_stats(message.from_user.id, games_played=1)


# ============= КОМАНДЫ ЗАМЕТОК =============

@bot.message_handler(commands=['notes'])
def notes_command(message: types.Message):
    """Показать заметки"""
    user_id = message.from_user.id
    notes = db.list_notes(user_id)

    if not notes:
        bot.send_message(
            message.chat.id,
            "📝 У вас пока нет заметок.\n"
            "Используйте /addnote [текст] чтобы добавить заметку.",
            reply_markup=create_notes_keyboard(user_id)
        )
        return

    notes_text = formatting.format_text(
        formatting.hbold("📝 Ваши заметки"),
        "",
        *[f"{i + 1}. {note['text'][:50]}..." if len(note['text']) > 50 else f"{i + 1}. {note['text']}"
          for i, note in enumerate(notes[:10])],
        "",
        f"📊 Всего заметок: {len(notes)}",
        "",
        formatting.hitalic("Используйте /delnote [номер] для удаления")
    )

    bot.send_message(
        message.chat.id,
        notes_text,
        parse_mode='HTML',
        reply_markup=create_notes_keyboard(user_id)
    )


@bot.message_handler(commands=['addnote'])
def add_note_command(message: types.Message):
    """Добавить заметку"""
    text = message.text.replace('/addnote', '', 1).strip()

    if not text:
        bot.reply_to(
            message,
            "📝 Использование: /addnote [текст заметки]\n"
            "Пример: /addnote Купить молоко и хлеб"
        )
        return

    try:
        note_id = db.add_note(message.from_user.id, text)
        bot.reply_to(
            message,
            f"✅ Заметка #{note_id} добавлена:\n{text}"
        )
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка при добавлении заметки: {e}")


@bot.message_handler(commands=['delnote'])
def delete_note_command(message: types.Message):
    """Удалить заметку"""
    try:
        note_id = int(message.text.replace('/delnote', '', 1).strip())

        if db.delete_note(message.from_user.id, note_id):
            bot.reply_to(message, f"✅ Заметка #{note_id} удалена")
        else:
            bot.reply_to(message, "❌ Заметка не найдена или нет прав для удаления")

    except ValueError:
        bot.reply_to(
            message,
            "❌ Использование: /delnote [номер заметки]\n"
            "Пример: /delnote 1"
        )


# ============= КОМАНДЫ ПЕРСОНАЖЕЙ =============

@bot.message_handler(commands=['characters'])
def characters_command(message: types.Message):
    """Показать персонажей"""
    characters = db.list_characters()

    if not characters:
        bot.reply_to(message, "❌ Список персонажей пуст")
        return

    chars_text = formatting.format_text(
        formatting.hbold("🤖 Доступные персонажи"),
        "",
        *[f"{char['id']}. {char['name']}" for char in characters],
        "",
        "Используйте /setcharacter [номер] чтобы выбрать персонажа",
        "Пример: /setcharacter 1",
        "",
        formatting.hitalic("Текущий персонаж будет использоваться для ответов")
    )

    bot.send_message(
        message.chat.id,
        chars_text,
        parse_mode='HTML',
        reply_markup=create_characters_keyboard()
    )


@bot.message_handler(commands=['mycharacter'])
def my_character_command(message: types.Message):
    """Показать текущего персонажа"""
    try:
        character = db.get_user_character(message.from_user.id)

        char_text = formatting.format_text(
            formatting.hbold("🎭 Ваш текущий персонаж"),
            "",
            f"👤 Имя: {character['name']}",
            f"🆔 ID: {character['id']}",
            "",
            formatting.hunderline("Описание:"),
            character['prompt'][:200] + ("..." if len(character['prompt']) > 200 else ""),
            "",
            formatting.hitalic("Все ответы будут в стиле этого персонажа")
        )

        bot.reply_to(message, char_text, parse_mode='HTML')

    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}")


@bot.message_handler(commands=['setcharacter'])
def set_character_command(message: types.Message):
    """Выбрать персонажа"""
    try:
        character_id = int(message.text.replace('/setcharacter', '', 1).strip())
        character = db.set_user_character(message.from_user.id, character_id)

        bot.reply_to(
            message,
            f"✅ Персонаж изменен на: {character['name']}\n"
            f"Теперь я буду отвечать в стиле этого персонажа!"
        )

    except ValueError as e:
        bot.reply_to(
            message,
            f"❌ {str(e)}\n"
            "Использование: /setcharacter [номер]\n"
            "Пример: /setcharacter 1\n\n"
            "Используйте /characters чтобы увидеть список"
        )
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка: {e}")


# ============= ИНСТРУМЕНТЫ =============

@bot.message_handler(commands=['calc'])
def calc_command(message: types.Message):
    """Калькулятор"""
    expression = message.text.replace('/calc', '', 1).strip()

    if not expression:
        bot.reply_to(
            message,
            "🧮 Калькулятор\n\n"
            "Использование: /calc [выражение]\n"
            "Примеры:\n"
            "/calc 2+3*4\n"
            "/calc (10+5)/3\n"
            "/calc sqrt(16)\n"
            "/calc sin(30)"
        )
        return

    # Безопасная обработка математических выражений
    allowed_chars = set('0123456789+-*/(). ')
    if not all(c in allowed_chars for c in expression):
        bot.reply_to(message, "❌ Выражение содержит недопустимые символы")
        return

    try:
        # Простые математические операции
        result = eval(expression, {"__builtins__": {}}, {
            "sqrt": math.sqrt,
            "sin": math.sin,
            "cos": math.cos,
            "tan": math.tan,
            "pi": math.pi,
            "e": math.e
        })

        calc_text = formatting.format_text(
            formatting.hbold("🧮 Результат расчета"),
            "",
            f"📝 Выражение: {expression}",
            f"✅ Результат: {result}",
            "",
            formatting.hitalic("Простой математический калькулятор")
        )

        bot.reply_to(message, calc_text, parse_mode='HTML')

    except ZeroDivisionError:
        bot.reply_to(message, "❌ Ошибка: деление на ноль")
    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка расчета: {str(e)}")


@bot.message_handler(commands=['time'])
def time_command(message: types.Message):
    """Текущее время"""
    now = datetime.datetime.now()

    time_text = formatting.format_text(
        formatting.hbold("🕒 Текущее время и дата"),
        "",
        f"📅 Дата: {now.strftime('%d.%m.%Y')}",
        f"⏰ Время: {now.strftime('%H:%M:%S')}",
        f"📆 День недели: {['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'][now.weekday()]}",
        f"#️⃣ День года: {now.timetuple().tm_yday}",
        "",
        formatting.hitalic("Часовой пояс: Московское время (UTC+3)")
    )

    bot.reply_to(message, time_text, parse_mode='HTML')


@bot.message_handler(commands=['weather'])
def weather_command(message: types.Message):
    """Погода в Москве"""
    try:
        # Используем Open-Meteo API (бесплатный)
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": 55.7558,
            "longitude": 37.6173,
            "current": "temperature_2m",
            "timezone": "Europe/Moscow"
        }

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        temperature = data["current"]["temperature_2m"]

        weather_text = formatting.format_text(
            formatting.hbold("🌤 Погода в Москве"),
            "",
            f"🌡 Температура: {temperature}°C",
            f"📍 Координаты: 55.7558° N, 37.6173° E",
            f"⏰ Обновлено: {datetime.datetime.now().strftime('%H:%M')}",
            "",
            formatting.hitalic("Данные предоставлены Open-Meteo API")
        )

        bot.reply_to(message, weather_text, parse_mode='HTML')

    except Exception as e:
        bot.reply_to(
            message,
            f"🌤 Погода в Москве: примерно +5°C, облачно\n\n"
            f"❌ Не удалось получить актуальные данные: {str(e)[:50]}..."
        )


@bot.message_handler(commands=['quote'])
def quote_command(message: types.Message):
    """Цитата дня"""
    quote = get_daily_quote()

    quote_text = formatting.format_text(
        formatting.hbold("💫 Цитата дня"),
        "",
        formatting.hitalic(f"«{quote['text']}»"),
        "",
        f"— {quote['author']}",
        "",
        formatting.hitalic("Хорошего дня! 🌟")
    )

    bot.reply_to(message, quote_text, parse_mode='HTML')


@bot.message_handler(commands=['fact'])
def fact_command(message: types.Message):
    """Интересный факт"""
    fact = get_fun_fact()

    fact_text = formatting.format_text(
        formatting.hbold("🤔 Интересный факт"),
        "",
        fact,
        "",
        formatting.hitalic("#факт #познавательно")
    )

    bot.reply_to(message, fact_text, parse_mode='HTML')


@bot.message_handler(commands=['joke'])
def joke_command(message: types.Message):
    """Шутка"""
    joke = get_joke()

    bot.reply_to(
        message,
        f"🎭 Шутка дня:\n\n{joke}\n\n"
        f"😄 Надеюсь, поднял настроение!"
    )


@bot.message_handler(commands=['qr'])
def qr_command(message: types.Message):
    """Генератор QR-кода"""
    text = message.text.replace('/qr', '', 1).strip()

    if not text:
        bot.reply_to(
            message,
            "📱 Генератор QR-кода\n\n"
            "Использование: /qr [текст или URL]\n"
            "Примеры:\n"
            "/qr https://google.com\n"
            "/qr Привет, мир!\n"
            "/qr Мои контакты: +79991234567"
        )
        return

    try:
        qr_img = create_qr_code(text)

        caption = formatting.format_text(
            "✅ QR-код создан:",
            f"Текст: {text[:50]}..." if len(text) > 50 else f"Текст: {text}",
            "",
            formatting.hitalic("Сохраните или отсканируйте код")
        )

        bot.send_photo(
            message.chat.id,
            qr_img,
            caption=caption,
            parse_mode='HTML'
        )

    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка создания QR-кода: {e}")


# ============= СТАТИСТИКА =============

@bot.message_handler(commands=['stats', 'profile'])
def stats_command(message: types.Message):
    """Статистика пользователя"""
    user_id = message.from_user.id
    user = message.from_user

    try:
        stats = db.get_user_stats(user_id)
        character = db.get_user_character(user_id)

        # Рассчитываем винрейт
        win_rate = (stats['games_won'] / stats['games_played'] * 100) if stats['games_played'] > 0 else 0

        stats_text = formatting.format_text(
            formatting.hbold("📊 Ваша статистика"),
            "",
            f"👤 Пользователь: {get_user_name(user)}",
            f"🆔 ID: {user_id}",
            "",
            formatting.hunderline("🎮 Игры:"),
            f"Всего игр: {stats['games_played']}",
            f"Побед: {stats['games_won']}",
            f"Винрейт: {win_rate:.1f}%",
            "",
            formatting.hunderline("📝 Заметки:"),
            f"Всего заметок: {stats['notes_count']}",
            "",
            formatting.hunderline("🤖 Персонаж:"),
            f"Текущий: {character['name']}",
            f"Сообщений: {stats['messages_count']}",
            "",
            f"📅 Последняя активность: {stats['last_active'] or 'никогда'}",
            "",
            formatting.hitalic("Продолжайте в том же духе! 💪")
        )

        bot.send_message(message.chat.id, stats_text, parse_mode='HTML')

    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка получения статистики: {e}")


@bot.message_handler(commands=['top'])
def top_command(message: types.Message):
    """Топ игроков"""
    try:
        # Получаем всех пользователей из БД
        import sqlite3
        conn = sqlite3.connect('bot.db')
        cursor = conn.cursor()

        cursor.execute('''
        SELECT us.user_id, us.games_won, us.games_played, 
               (CASE WHEN us.games_played > 0 THEN (us.games_won * 100.0 / us.games_played) ELSE 0 END) as win_rate
        FROM user_stats us
        WHERE us.games_played > 0
        ORDER BY us.games_won DESC, win_rate DESC
        LIMIT 10
        ''')

        top_players = cursor.fetchall()
        conn.close()

        if not top_players:
            bot.reply_to(message, "🏆 Топ игроков пуст. Будьте первым!")
            return

        top_text = formatting.format_text(
            formatting.hbold("🏆 Топ 10 игроков"),
            "",
            *[f"{i + 1}. ID{player[0]}: {player[1]} побед ({player[3]:.1f}%)"
              for i, player in enumerate(top_players)],
            "",
            formatting.hitalic("Играйте больше, чтобы попасть в топ!")
        )

        bot.send_message(message.chat.id, top_text, parse_mode='HTML')

    except Exception as e:
        bot.reply_to(message, f"❌ Ошибка получения топа: {e}")


# ============= ОБРАБОТЧИКИ КНОПОК =============

@bot.message_handler(func=lambda m: m.text == "🎮 Игры")
def games_button(message: types.Message):
    game_command(message)


@bot.message_handler(func=lambda m: m.text == "📝 Заметки")
def notes_button(message: types.Message):
    notes_command(message)


@bot.message_handler(func=lambda m: m.text == "🤖 Персонажи")
def characters_button(message: types.Message):
    characters_command(message)


@bot.message_handler(func=lambda m: m.text == "🧮 Калькулятор")
def calc_button(message: types.Message):
    bot.reply_to(
        message,
        "🧮 Калькулятор\n\n"
        "Использование: /calc [выражение]\n"
        "Пример: /calc 2+3*4\n\n"
        "Или введите выражение прямо здесь:"
    )


@bot.message_handler(func=lambda m: m.text == "🌤 Погода")
def weather_button(message: types.Message):
    weather_command(message)


@bot.message_handler(func=lambda m: m.text == "⏰ Время")
def time_button(message: types.Message):
    time_command(message)


@bot.message_handler(func=lambda m: m.text == "📊 Статистика")
def stats_button(message: types.Message):
    stats_command(message)


@bot.message_handler(func=lambda m: m.text == "ℹ️ Помощь")
def help_button(message: types.Message):
    help_command(message)


# ============= ОБРАБОТЧИКИ CALLBACK =============

@bot.callback_query_handler(func=lambda call: call.data.startswith('game_'))
def game_callback(call: types.CallbackQuery):
    """Обработчик выбора игры"""
    game_type = call.data.split('_')[1]

    if game_type == 'guess':
        guess_game_command(call.message)
    elif game_type == 'rps':
        rps_game_command(call.message)
    elif game_type == 'dice':
        dice_command(call.message)
    elif game_type == 'quiz':
        bot.answer_callback_query(call.id, "🧠 Викторина скоро будет добавлена!")

    bot.edit_message_reply_markup(
        call.message.chat.id,
        call.message.message_id,
        reply_markup=None
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith('rps_'))
def rps_choice_callback(call: types.CallbackQuery):
    """Обработчик выбора в КНБ"""
    user_id = call.from_user.id

    if user_id not in active_games or not isinstance(active_games[user_id], RPSGame):
        bot.answer_callback_query(call.id, "Игра не активна!")
        return

    game = active_games[user_id]

    # Определяем выбор пользователя
    choice_map = {
        'rps_rock': "✊ Камень",
        'rps_paper': "✋ Бумага",
        'rps_scissors': "✌️ Ножницы"
    }

    user_choice = choice_map[call.data]
    bot_choice, result = game.play_round(user_choice)

    # Формируем текст результата
    status_text = f"🎮 Раунд {game.rounds_played}/{game.max_rounds}\n"
    status_text += f"Вы: {user_choice}\n"
    status_text += f"Бот: {bot_choice}\n"
    status_text += f"{result}\n\n"
    status_text += f"Счет: Вы {game.user_score} - {game.bot_score} Бот"

    # Проверяем окончание игры
    if game.user_score >= 2 or game.bot_score >= 2 or game.rounds_played >= game.max_rounds:
        if game.user_score > game.bot_score:
            final_result = "🎉 Вы выиграли игру!"
            games_won = 1
        elif game.user_score < game.bot_score:
            final_result = "😢 Бот выиграл игру!"
            games_won = 0
        else:
            final_result = "🤝 Ничья!"
            games_won = 0

        status_text += f"\n\n{final_result}"

        # Обновляем статистику
        db.update_user_stats(user_id, games_played=1, games_won=games_won)
        del active_games[user_id]

        bot.edit_message_text(
            status_text,
            call.message.chat.id,
            call.message.message_id
        )
    else:
        # Показываем клавиатуру для следующего хода
        keyboard = types.InlineKeyboardMarkup(row_width=3)
        keyboard.add(
            types.InlineKeyboardButton("✊ Камень", callback_data="rps_rock"),
            types.InlineKeyboardButton("✋ Бумага", callback_data="rps_paper"),
            types.InlineKeyboardButton("✌️ Ножницы", callback_data="rps_scissors")
        )

        bot.edit_message_text(
            status_text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard
        )

    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith('char_'))
def character_callback(call: types.CallbackQuery):
    """Обработчик выбора персонажа"""
    if call.data == 'char_more':
        characters = db.list_characters()
        keyboard = types.InlineKeyboardMarkup(row_width=2)

        for char in characters[6:]:
            keyboard.add(
                types.InlineKeyboardButton(
                    char['name'],
                    callback_data=f"char_{char['id']}"
                )
            )

        keyboard.add(types.InlineKeyboardButton("◀️ Назад", callback_data="back_chars"))

        bot.edit_message_reply_markup(
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard
        )
        bot.answer_callback_query(call.id)
        return

    if call.data == 'back_chars':
        bot.edit_message_reply_markup(
            call.message.chat.id,
            call.message.message_id,
            reply_markup=create_characters_keyboard()
        )
        bot.answer_callback_query(call.id)
        return

    try:
        character_id = int(call.data.split('_')[1])
        character = db.set_user_character(call.from_user.id, character_id)

        bot.answer_callback_query(
            call.id,
            f"Выбран персонаж: {character['name']}"
        )

        bot.edit_message_text(
            f"✅ Персонаж изменен на: {character['name']}\n"
            f"Теперь я буду отвечать в стиле этого персонажа!",
            call.message.chat.id,
            call.message.message_id
        )

    except Exception as e:
        bot.answer_callback_query(call.id, f"Ошибка: {str(e)[:50]}")


@bot.callback_query_handler(func=lambda call: call.data == 'back_main')
def back_main_callback(call: types.CallbackQuery):
    """Вернуться в главное меню"""
    bot.edit_message_text(
        "📱 Главное меню",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=None
    )

    bot.send_message(
        call.message.chat.id,
        "Выберите раздел:",
        reply_markup=create_main_keyboard()
    )

    bot.answer_callback_query(call.id)


# ============= ОБРАБОТКА ОБЫЧНЫХ СООБЩЕНИЙ =============

@bot.message_handler(func=lambda m: True)
def handle_text_message(message: types.Message):
    """Обработка обычных текстовых сообщений"""
    user_id = message.from_user.id
    text = message.text

    # Обновляем статистику сообщений
    db.update_user_stats(user_id, messages_count=1)

    # Проверяем, не является ли это математическим выражением
    if all(c in '0123456789+-*/(). ' for c in text.replace(' ', '')):
        try:
            # Пытаемся вычислить как выражение
            result = eval(text, {"__builtins__": {}}, {
                "sqrt": math.sqrt,
                "sin": math.sin,
                "cos": math.cos,
                "tan": math.tan,
                "pi": math.pi,
                "e": math.e
            })

            bot.reply_to(
                message,
                f"🧮 Результат: {result}\n\n"
                f"💡 Для сложных вычислений используйте /calc"
            )
            return
        except:
            pass

    # Получаем персонажа пользователя
    try:
        character = db.get_user_character(user_id)

        # Генерируем ответ в стиле персонажа
        responses = [
            f"🎭 {character['name']} говорит:\n\"Интересное замечание! Как персонаж, я должен ответить соответствующим образом.\"",
            f"🤖 {character['name']} отвечает:\n\"Вы задаете хороший вопрос. Позвольте мне подумать над ответом в моем стиле...\"",
            f"💫 От лица {character['name']}:\n\"В моей вселенной на такой вопрос отвечают особым образом. Но сейчас я просто помогу вам!\"",
            f"🌟 {character['name']} размышляет:\n\"Это напоминает мне одну историю... Однако, сейчас важно ответить на ваш вопрос.\""
        ]

        response = random.choice(responses)

        # Добавляем случайный эмодзи
        emoji = random.choice(["✨", "🎯", "💡", "🔮", "🧠", "🤔", "💭"])
        response = f"{emoji} {response}"

        # Имитируем задержку печатания
        bot.send_chat_action(message.chat.id, 'typing')
        import time
        time.sleep(random.uniform(0.5, 1.5))

        bot.reply_to(message, response)

    except Exception as e:
        logger.error(f"Ошибка при генерации ответа: {e}")
        bot.reply_to(
            message,
            f"👋 Привет! Вы написали: {text}\n\n"
            f"Используйте /help чтобы увидеть все команды."
        )


# ============= ЗАПУСК БОТА =============

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 Умный Telegram Бот")
    print("=" * 60)

    try:
        # Проверяем подключение
        bot_info = bot.get_me()
        print(f"✅ Бот: @{bot_info.username}")
        print(f"✅ Имя: {bot_info.first_name}")
        print(f"✅ ID: {bot_info.id}")
        print("=" * 60)

        # Проверяем базу данных
        try:
            models = db.list_models()
            characters = db.list_characters()
            print(f"✅ Моделей AI: {len(models)}")
            print(f"✅ Персонажей: {len(characters)}")
        except Exception as e:
            print(f"⚠️ Предупреждение БД: {e}")

        print("✅ Бот готов к работе!")
        print("=" * 60)
        print("📱 Перейдите в Telegram и начните общение с ботом")
        print("=" * 60)

        # Запускаем бота
        bot.infinity_polling()

    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        print("=" * 60)
        print("Проверьте:")
        print("1. Токен в файле .env правильный")
        print("2. Есть подключение к интернету")
        print("3. Бот не заблокирован")
        print("=" * 60)