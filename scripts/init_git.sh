#!/bin/bash

# Скрипт инициализации Git репозитория
# Использование: ./scripts/init_git.sh [remote_url]

set -e

REMOTE_URL="${1:-}"
PROJECT_DIR="/home/user1/sites/brhelper"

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

log "Инициализация Git репозитория..."

# Переходим в директорию проекта
cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# Проверяем наличие Git
if ! command -v git &> /dev/null; then
    error "Git не установлен. Установите: apt-get install git"
fi

# Инициализируем репозиторий (если еще не инициализирован)
if [ ! -d ".git" ]; then
    log "Инициализация нового Git репозитория..."
    git init
else
    warning "Git репозиторий уже инициализирован"
fi

# Добавляем remote (если указан)
if [ -n "$REMOTE_URL" ]; then
    log "Добавление remote: $REMOTE_URL"
    git remote remove origin 2>/dev/null || true
    git remote add origin "$REMOTE_URL"
    log "Remote добавлен. Для отправки кода используйте: git push -u origin main"
fi

# Создаем начальный коммит (если еще нет коммитов)
if [ -z "$(git log --oneline 2>/dev/null)" ]; then
    log "Создание начального коммита..."
    git add .
    git commit -m "Initial commit: Production version" || warning "Не удалось создать коммит (возможно, нет изменений)"
fi

# Создаем ветку develop
log "Создание ветки develop..."
git checkout -b develop 2>/dev/null || git checkout develop

log "Git репозиторий готов!"
log ""
log "Следующие шаги:"
log "1. Если указан remote URL, настройте доступ: git push -u origin main"
log "2. Отправьте ветку develop: git push -u origin develop"
log "3. На локальном компьютере: git clone <remote_url>"
log "4. Переключитесь на develop: git checkout develop"




