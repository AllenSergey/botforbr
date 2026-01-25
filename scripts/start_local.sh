#!/bin/bash

# Скрипт запуска локальной тестовой версии бота
# Использование: ./scripts/start_local.sh

set -e

PROJECT_DIR="/home/user1/sites/brhelper"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[LOCAL]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

log "Запуск локальной тестовой версии бота..."

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# Устанавливаем переменную окружения для локальной разработки
export ENVIRONMENT=local

# Проверяем наличие .env.local
if [ ! -f ".env.local" ]; then
    warning ".env.local не найден. Создайте его на основе .env.example"
    warning "Или запустите: ./scripts/setup_dev_prod.sh"
fi

# Останавливаем старые процессы локальной версии
log "Остановка старых процессов..."
pkill -f "ENVIRONMENT=local.*main.py" 2>/dev/null || true
pkill -f "ENVIRONMENT=local.*run_web.py" 2>/dev/null || true
sleep 1

# Очищаем кэш Python
log "Очистка кэша Python..."
find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

# Проверяем, что мы на ветке develop
CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "")
if [ "$CURRENT_BRANCH" != "develop" ] && [ -n "$CURRENT_BRANCH" ]; then
    warning "Вы не на ветке develop. Текущая ветка: $CURRENT_BRANCH"
    read -p "Продолжить? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Запускаем бота с переменной окружения
log "Запуск бота (локальная версия)..."
nohup env ENVIRONMENT=local python3 main.py >> bot_local.log 2>&1 &
BOT_PID=$!
sleep 2

# Запускаем веб-сервер с переменной окружения
log "Запуск веб-сервера (локальная версия)..."
nohup env ENVIRONMENT=local python3 run_web.py >> web_local.log 2>&1 &
WEB_PID=$!
sleep 2

# Проверяем статус
log "Проверка статуса..."
sleep 1

BOT_RUNNING=$(pgrep -f "ENVIRONMENT=local.*main.py" | head -1)
WEB_RUNNING=$(pgrep -f "ENVIRONMENT=local.*run_web.py" | head -1)

if [ -n "$BOT_RUNNING" ]; then
    log "✓ БОТ ЗАПУЩЕН (PID: $BOT_RUNNING)"
else
    error "✗ БОТ НЕ ЗАПУЩЕН!"
    log "Последние строки лога:"
    tail -10 bot_local.log 2>/dev/null || true
fi

if [ -n "$WEB_RUNNING" ]; then
    log "✓ ВЕБ-СЕРВЕР ЗАПУЩЕН (PID: $WEB_RUNNING)"
else
    warning "✗ ВЕБ-СЕРВЕР НЕ ЗАПУЩЕН!"
    log "Последние строки лога:"
    tail -10 web_local.log 2>/dev/null || true
fi

log ""
log "=========================================="
log "Локальная версия запущена!"
log "База данных: database_test.db"
log "Логи бота: tail -f bot_local.log"
log "Логи веб-сервера: tail -f web_local.log"
log "=========================================="










