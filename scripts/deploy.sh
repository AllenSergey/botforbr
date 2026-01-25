#!/bin/bash

# Скрипт автоматического деплоя на сервер
# Использование: ./scripts/deploy.sh [branch]
# По умолчанию использует ветку develop

set -e  # Остановка при ошибке

BRANCH=${1:-develop}
PROJECT_DIR="/home/user1/sites/brhelper"
LOG_FILE="$PROJECT_DIR/deploy.log"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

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

log "Начало деплоя из ветки: $BRANCH"

# Переходим в директорию проекта
cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# Проверяем наличие Git
if ! command -v git &> /dev/null; then
    error "Git не установлен"
fi

# Создаем бэкап БД перед обновлением
if [ -f "database.db" ]; then
    BACKUP_NAME="database_backup_$(date +%Y%m%d_%H%M%S).db"
    log "Создание бэкапа БД: $BACKUP_NAME"
    cp database.db "$BACKUP_NAME" || warning "Не удалось создать бэкап БД"
fi

# Останавливаем бота и веб-сервер
log "Остановка сервисов..."
pkill -f "python3.*main.py" || warning "Бот не был запущен"
pkill -f "python3.*run_web.py" || warning "Веб-сервер не был запущен"
sleep 2

# Обновляем код из Git
log "Обновление кода из Git..."
git fetch origin || error "Не удалось получить обновления из Git"
git checkout "$BRANCH" || error "Не удалось переключиться на ветку $BRANCH"
git pull origin "$BRANCH" || error "Не удалось обновить код"

# Проверяем наличие зависимостей
if [ -f "requirements.txt" ]; then
    log "Проверка зависимостей..."
    pip3 install -q -r requirements.txt || warning "Некоторые зависимости не установлены"
fi

# Запускаем бота
log "Запуск бота..."
nohup python3 -u main.py >> bot.log 2>&1 &
BOT_PID=$!
sleep 3

# Проверяем, что бот запустился
if ps -p $BOT_PID > /dev/null; then
    log "Бот запущен (PID: $BOT_PID)"
else
    error "Бот не запустился. Проверьте логи: tail -f bot.log"
fi

# Запускаем веб-сервер
log "Запуск веб-сервера..."
nohup python3 -u run_web.py >> web.log 2>&1 &
WEB_PID=$!
sleep 3

# Проверяем, что веб-сервер запустился
if ps -p $WEB_PID > /dev/null; then
    log "Веб-сервер запущен (PID: $WEB_PID)"
else
    error "Веб-сервер не запустился. Проверьте логи: tail -f web.log"
fi

# Показываем статус
log "Проверка статуса сервисов..."
sleep 2
ps aux | grep -E "python3.*(main.py|run_web.py)" | grep -v grep || warning "Сервисы не найдены в процессах"

log "Деплой завершен успешно!"
log "Логи бота: tail -f bot.log"
log "Логи веб-сервера: tail -f web.log"




