#!/usr/bin/env python3
"""
Скрипт для настройки команд бота в Telegram
"""

import requests
import json
from dotenv import load_dotenv
import os

load_dotenv()

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ Токен не найден в .env файле")
    exit(1)

# Команды бота
commands = [
    {
        "command": "start",
        "description": "🚀 Запустить бота"
    },
    {
        "command": "help",
        "description": "📚 Получить помощь"
    },
    {
        "command": "menu",
        "description": "📱 Главное меню"
    },
    {
        "command": "game",
        "description": "🎮 Выбрать игру"
    },
    {
        "command": "play",
        "description": "🎮 Быстрый старт игры"
    },
    {
        "command": "calc",
        "description": "🧮 Калькулятор"
    },
    {
        "command": "time",
        "description": "🕐 Текущее время"
    },
    {
        "command": "weather",
        "description": "🌤 Погода в Москве"
    },
    {
        "command": "quote",
        "description": "💫 Цитата дня"
    },
    {
        "command": "fact",
        "description": "🤔 Интересный факт"
    },
    {
        "command": "joke",
        "description": "🎭 Случайная шутка"
    },
    {
        "command": "translate",
        "description": "💬 Переводчик"
    },
    {
        "command": "wiki",
        "description": "📚 Поиск в Википедии"
    },
    {
        "command": "qr",
        "description": "📱 Генератор QR-кода"
    },
    {
        "command": "profile",
        "description": "👤 Ваш профиль"
    },
    {
        "command": "stats",
        "description": "📊 Статистика"
    },
    {
        "command": "settings",
        "description": "⚙️ Настройки"
    },
    {
        "command": "feedback",
        "description": "📢 Отправить отзыв"
    },
    {
        "command": "donate",
        "description": "💝 Поддержать проект"
    },
    {
        "command": "about",
        "description": "ℹ️ О боте"
    }
]


def set_bot_commands():
    """Установка команд бота"""
    url = f"https://api.telegram.org/bot{TOKEN}/setMyCommands"

    payload = {
        "commands": commands,
        "scope": {
            "type": "all_private_chats"
        },
        "language_code": "ru"
    }

    headers = {
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()

        result = response.json()
        if result.get("ok"):
            print("✅ Команды бота успешно обновлены!")
            print(f"📝 Установлено {len(commands)} команд")
        else:
            print(f"❌ Ошибка: {result.get('description')}")

    except Exception as e:
        print(f"❌ Ошибка при установке команд: {e}")


def get_bot_info():
    """Получить информацию о боте"""
    url = f"https://api.telegram.org/bot{TOKEN}/getMe"

    try:
        response = requests.get(url)
        response.raise_for_status()

        result = response.json()
        if result.get("ok"):
            bot_info = result["result"]
            print("🤖 Информация о боте:")
            print(f"  Имя: {bot_info['first_name']}")
            print(f"  Username: @{bot_info['username']}")
            print(f"  ID: {bot_info['id']}")
            print(f"  Может читать группы: {bot_info.get('can_join_groups', 'N/A')}")
            print(f"  Поддержка инлайн: {bot_info.get('supports_inline_queries', 'N/A')}")
        else:
            print("❌ Не удалось получить информацию о боте")

    except Exception as e:
        print(f"❌ Ошибка: {e}")


if __name__ == "__main__":
    print("🤖 Настройка команд Telegram бота")
    print("=" * 40)

    get_bot_info()
    print("\n" + "=" * 40)
    set_bot_commands()