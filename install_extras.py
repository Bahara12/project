#!/usr/bin/env python3
"""
Установка дополнительных компонентов для бота
"""

import subprocess
import sys
import os


def install_packages():
    """Установка пакетов"""
    packages = [
        'pyTelegramBotAPI',
        'python-dotenv',
        'requests',
        'Pillow',
        'qrcode[pil]',
        'wikipedia-api',
        'googletrans',
        'numpy',
        'matplotlib',
        'pandas'
    ]

    print("🔧 Установка зависимостей...")
    for package in packages:
        print(f"📦 Устанавливаю {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

    print("✅ Все зависимости установлены!")


def create_directories():
    """Создание необходимых директорий"""
    directories = ['data', 'logs', 'cache', 'temp']

    print("📁 Создаю директории...")
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"  ✅ Создана директория: {directory}")
        else:
            print(f"  📁 Директория уже существует: {directory}")

    print("✅ Директории созданы!")


def setup_config():
    """Настройка конфигурации"""
    if not os.path.exists('.env'):
        print("📝 Создаю файл .env...")
        with open('.env', 'w', encoding='utf-8') as f:
            f.write("""TOKEN=your_telegram_bot_token_here
DB_PATH=bot.db

# Настройки
LOG_LEVEL=INFO
WEATHER_API_TIMEOUT=10
""")
        print("✅ Файл .env создан! Не забудьте добавить токен бота.")
    else:
        print("📁 Файл .env уже существует.")


if __name__ == "__main__":
    print("🚀 Настройка Ultimate Telegram Bot")
    print("=" * 40)

    try:
        create_directories()
        setup_config()
        install_packages()

        print("\n" + "=" * 40)
        print("🎉 Настройка завершена успешно!")
        print("\nСледующие шаги:")
        print("1. Откройте файл .env и добавьте токен бота")
        print("2. Запустите бота: python main.py")
        print("3. Наслаждайтесь новыми функциями!")

    except Exception as e:
        print(f"❌ Ошибка при настройке: {e}")
        sys.exit(1)