#!/bin/bash

# Скрипт деплоя на продакшн (выполняется на сервере)
# Использование: ./scripts/deploy_prod.sh [branch]
# По умолчанию использует ветку main

set -e

BRANCH=${1:-main}
PROJECT_DIR="/home/user1/sites/brhelper"
LOG_FILE="$PROJECT_DIR/deploy_prod.log"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

log "=========================================="
log "ДЕПЛОЙ НА ПРОДАКШН"
log "Ветка: $BRANCH"
log "=========================================="

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# Проверяем наличие Git
if ! command -v git &> /dev/null; then
    error "Git не установлен"
fi

# Проверяем, что мы на правильной ветке
CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "")
if [ "$CURRENT_BRANCH" != "$BRANCH" ]; then
    warning "Текущая ветка: $CURRENT_BRANCH, переключаемся на $BRANCH"
    git checkout "$BRANCH" || error "Не удалось переключиться на ветку $BRANCH"
fi

# Создаем бэкап БД перед обновлением
if [ -f "database.db" ]; then
    BACKUP_DIR="backups"
    mkdir -p "$BACKUP_DIR"
    BACKUP_NAME="$BACKUP_DIR/database_backup_$(date +%Y%m%d_%H%M%S).db"
    log "Создание бэкапа БД: $BACKUP_NAME"
    cp database.db "$BACKUP_NAME" || warning "Не удалось создать бэкап БД"
    # Удаляем старые бэкапы (оставляем последние 10)
    ls -t "$BACKUP_DIR"/database_backup_*.db 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null || true
fi

# Останавливаем продакшн сервисы
log "Остановка продакшн сервисов..."
pkill -f "python3.*main.py" 2>/dev/null || warning "Бот не был запущен"
pkill -f "python3.*run_web.py" 2>/dev/null || warning "Веб-сервер не был запущен"
sleep 2

# Обновляем код из Git
log "Обновление кода из Git..."
git fetch origin || error "Не удалось получить обновления из Git"
git pull origin "$BRANCH" || error "Не удалось обновить код"

# Показываем последние коммиты
log "Последние коммиты:"
git log --oneline -5 | tee -a "$LOG_FILE"

# Проверяем наличие зависимостей
if [ -f "requirements.txt" ]; then
    log "Проверка зависимостей..."
    pip3 install -q -r requirements.txt || warning "Некоторые зависимости не установлены"
fi

# Очищаем кэш Python
log "Очистка кэша Python..."
find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true

# Убеждаемся, что используется продакшн окружение
unset ENVIRONMENT
export ENVIRONMENT=production

# Запускаем бота
log "Запуск бота (продакшн)..."
nohup python3 -u main.py >> bot.log 2>&1 &
BOT_PID=$!
sleep 3

# Проверяем, что бот запустился
if ps -p $BOT_PID > /dev/null 2>&1; then
    log "✓ Бот запущен (PID: $BOT_PID)"
else
    error "✗ Бот не запустился. Проверьте логи: tail -f bot.log"
fi

# Запускаем веб-сервер
log "Запуск веб-сервера (продакшн)..."
nohup python3 -u run_web.py >> web.log 2>&1 &
WEB_PID=$!
sleep 3

# Проверяем, что веб-сервер запустился
if ps -p $WEB_PID > /dev/null 2>&1; then
    log "✓ Веб-сервер запущен (PID: $WEB_PID)"
else
    error "✗ Веб-сервер не запустился. Проверьте логи: tail -f web.log"
fi

# Финальная проверка
log "Проверка статуса сервисов..."
sleep 2
BOT_RUNNING=$(pgrep -f "python3.*main.py" | head -1)
WEB_RUNNING=$(pgrep -f "python3.*run_web.py" | head -1)

if [ -n "$BOT_RUNNING" ] && [ -n "$WEB_RUNNING" ]; then
    log ""
    log "=========================================="
    log "✓ ДЕПЛОЙ ЗАВЕРШЕН УСПЕШНО!"
    log "=========================================="
    log "Бот PID: $BOT_RUNNING"
    log "Веб-сервер PID: $WEB_RUNNING"
    log ""
    log "Логи:"
    log "  tail -f bot.log"
    log "  tail -f web.log"
    log "=========================================="
else
    error "Сервисы не запущены!"
fi










