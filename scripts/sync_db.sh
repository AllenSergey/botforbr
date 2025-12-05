#!/bin/bash

# Скрипт синхронизации БД с сервера на локальный компьютер
# Использование: ./scripts/sync_db.sh [server_user@server_host:/path/to/database.db]
# По умолчанию: user1@your-server:/home/user1/sites/brhelper/database.db

set -e

# Настройки по умолчанию (измените под свои)
SERVER="${1:-user1@your-server:/home/user1/sites/brhelper/database.db}"
LOCAL_DIR="."
BACKUP_DIR="./db_backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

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

log "Начало синхронизации БД..."

# Создаем директорию для бэкапов
mkdir -p "$BACKUP_DIR"

# Проверяем наличие scp
if ! command -v scp &> /dev/null; then
    error "scp не установлен. Установите openssh-client"
fi

# Создаем бэкап текущей тестовой БД (если существует)
if [ -f "$LOCAL_DIR/database_test.db" ]; then
    BACKUP_NAME="$BACKUP_DIR/database_test_backup_$TIMESTAMP.db"
    log "Создание бэкапа текущей тестовой БД: $BACKUP_NAME"
    cp "$LOCAL_DIR/database_test.db" "$BACKUP_NAME" || warning "Не удалось создать бэкап"
fi

# Копируем БД с сервера
log "Копирование БД с сервера..."
scp "$SERVER" "$LOCAL_DIR/database_test.db" || error "Не удалось скопировать БД с сервера"

# Проверяем, что файл скопировался
if [ -f "$LOCAL_DIR/database_test.db" ]; then
    SIZE=$(du -h "$LOCAL_DIR/database_test.db" | cut -f1)
    log "БД успешно скопирована (размер: $SIZE)"
else
    error "Файл БД не найден после копирования"
fi

# Обновляем config.py для использования тестовой БД (опционально)
# Это можно сделать вручную или через скрипт
log "Для использования тестовой БД установите в config.py:"
log "DATABASE_PATH = 'database_test.db'"
log "или используйте переменную окружения: DATABASE_PATH=database_test.db"

log "Синхронизация завершена успешно!"




