#!/bin/bash

# Скрипт для переключения на новый репозиторий
# Использование: ./scripts/switch_repo.sh <новый_url_репозитория>

set -e

NEW_REPO_URL=${1:-""}
PROJECT_DIR="/home/user1/sites/brhelper"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

if [ -z "$NEW_REPO_URL" ]; then
    error "Укажите URL нового репозитория!"
    echo "Использование: ./scripts/switch_repo.sh https://github.com/username/repo.git"
    exit 1
fi

log "Переключение на новый репозиторий: $NEW_REPO_URL"

# Обновляем remote URL
git remote set-url origin "$NEW_REPO_URL"

log "✓ Remote URL обновлен"

# Показываем текущий remote
log "Текущий remote:"
git remote -v

log ""
log "Теперь отправьте код в новый репозиторий:"
log "  git push -u origin main"
log "  git push -u origin develop"










