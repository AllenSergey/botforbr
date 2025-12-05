import os
from dotenv import load_dotenv

# Определяем окружение и загружаем соответствующий .env файл
ENVIRONMENT = os.getenv("ENVIRONMENT", "production")

if ENVIRONMENT == "local":
    # Для локальной разработки используем .env.local
    load_dotenv(".env.local")
    # Используем тестовую БД для локальной разработки
    DATABASE_PATH = os.getenv("DATABASE_PATH", "database_test.db")
else:
    # Для production используем стандартный .env
    load_dotenv()
    DATABASE_PATH = os.getenv("DATABASE_PATH", "database.db")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
UPLOAD_DIR = "uploads"
IMAGE_DIR = os.path.join(UPLOAD_DIR, "business_images")
CRAFT_IMAGES_DIR = os.path.join(UPLOAD_DIR, "craft_images")

# Настройки авторизации для веб-админки
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "kvp")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "kvp123")

# Список администраторов бота (Telegram user_id)
# Добавьте сюда ID администраторов через запятую
ADMIN_IDS = [
    # Пример: 123456789, 987654321
    # Получите свой ID через бота @userinfobot
    715444876
]

# URL веб-приложения для проверки кейсов
WEBAPP_URL = os.getenv("WEBAPP_URL", "http://localhost:8003")

# Создаем папки для загрузки изображений
os.makedirs(IMAGE_DIR, exist_ok=True)
os.makedirs(CRAFT_IMAGES_DIR, exist_ok=True)

