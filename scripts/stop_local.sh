#!/bin/bash

# Скрипт остановки локальной тестовой версии бота
# Использование: ./scripts/stop_local.sh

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

cd "$PROJECT_DIR" || exit 1

log "Остановка локальной тестовой версии..."

# Останавливаем процессы с ENVIRONMENT=local
BOT_PIDS=$(pgrep -f "ENVIRONMENT=local.*main.py" || true)
WEB_PIDS=$(pgrep -f "ENVIRONMENT=local.*run_web.py" || true)

if [ -n "$BOT_PIDS" ]; then
    log "Остановка бота..."
    echo "$BOT_PIDS" | xargs kill -9 2>/dev/null || true
    log "✓ Бот остановлен"
else
    warning "Бот не был запущен"
fi

if [ -n "$WEB_PIDS" ]; then
    log "Остановка веб-сервера..."
    echo "$WEB_PIDS" | xargs kill -9 2>/dev/null || true
    log "✓ Веб-сервер остановлен"
else
    warning "Веб-сервер не был запущен"
fi

log "Локальная версия остановлена"










