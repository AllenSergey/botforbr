#!/bin/bash

# Скрипт создания бэкапа базы данных
# Использование: ./scripts/backup_db.sh

set -e

PROJECT_DIR="/home/user1/sites/brhelper"
BACKUP_DIR="$PROJECT_DIR/backups"

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[BACKUP]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

cd "$PROJECT_DIR" || exit 1

mkdir -p "$BACKUP_DIR"

# Бэкап продакшн БД
if [ -f "database.db" ]; then
    BACKUP_NAME="$BACKUP_DIR/database_backup_$(date +%Y%m%d_%H%M%S).db"
    log "Создание бэкапа database.db..."
    cp database.db "$BACKUP_NAME"
    log "✓ Бэкап создан: $BACKUP_NAME"
    
    # Удаляем старые бэкапы (оставляем последние 20)
    ls -t "$BACKUP_DIR"/database_backup_*.db 2>/dev/null | tail -n +21 | xargs rm -f 2>/dev/null || true
    log "✓ Старые бэкапы очищены (оставлено последних 20)"
else
    warning "database.db не найден"
fi

# Бэкап тестовой БД (если есть)
if [ -f "database_test.db" ]; then
    BACKUP_NAME="$BACKUP_DIR/database_test_backup_$(date +%Y%m%d_%H%M%S).db"
    log "Создание бэкапа database_test.db..."
    cp database_test.db "$BACKUP_NAME"
    log "✓ Бэкап создан: $BACKUP_NAME"
fi

log "Готово!"










