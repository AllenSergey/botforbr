#!/bin/bash

# Скрипт восстановления БД из бэкапа
# Использование: ./scripts/restore_db.sh [backup_file.db]

set -e

BACKUP_FILE="${1:-}"
PROJECT_DIR="/home/user1/sites/brhelper"
BACKUP_DIR="$PROJECT_DIR/db_backups"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

if [ -z "$BACKUP_FILE" ]; then
    error "Укажите файл бэкапа для восстановления"
fi

# Если указан только имя файла, ищем в директории бэкапов
if [ ! -f "$BACKUP_FILE" ] && [ -f "$BACKUP_DIR/$BACKUP_FILE" ]; then
    BACKUP_FILE="$BACKUP_DIR/$BACKUP_FILE"
fi

if [ ! -f "$BACKUP_FILE" ]; then
    error "Файл бэкапа не найден: $BACKUP_FILE"
fi

log "Восстановление БД из бэкапа: $BACKUP_FILE"

# Переходим в директорию проекта
cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# Останавливаем бота и веб-сервер
log "Остановка сервисов..."
pkill -f "python3.*main.py" || warning "Бот не был запущен"
pkill -f "python3.*run_web.py" || warning "Веб-сервер не был запущен"
sleep 2

# Создаем бэкап текущей БД перед восстановлением
if [ -f "database.db" ]; then
    CURRENT_BACKUP="database_before_restore_$(date +%Y%m%d_%H%M%S).db"
    log "Создание бэкапа текущей БД: $CURRENT_BACKUP"
    cp database.db "$CURRENT_BACKUP" || warning "Не удалось создать бэкап"
fi

# Восстанавливаем БД
log "Восстановление БД..."
cp "$BACKUP_FILE" database.db || error "Не удалось восстановить БД"

# Проверяем, что файл восстановился
if [ -f "database.db" ]; then
    SIZE=$(du -h database.db | cut -f1)
    log "БД успешно восстановлена (размер: $SIZE)"
else
    error "Файл БД не найден после восстановления"
fi

# Запускаем бота и веб-сервер
log "Запуск сервисов..."
nohup python3 -u main.py >> bot.log 2>&1 &
sleep 2
nohup python3 -u run_web.py >> web.log 2>&1 &
sleep 2

log "Восстановление завершено успешно!"




