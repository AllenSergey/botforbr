#!/bin/bash

# Скрипт инициализации рабочего процесса разработки
# Выполняется на сервере для первоначальной настройки

set -e

PROJECT_DIR="/home/user1/sites/brhelper"

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

log "=========================================="
log "Инициализация рабочего процесса разработки"
log "=========================================="

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

# 1. Инициализация Git (если еще не инициализирован)
if [ ! -d ".git" ]; then
    log "Инициализация Git репозитория..."
    git init
    
    # Создаем начальный коммит
    git add .
    git commit -m "Initial commit: Production version" || warning "Не удалось создать коммит"
    
    log "✓ Git репозиторий инициализирован"
    warning "⚠️  Не забудьте добавить remote: git remote add origin <url>"
else
    log "✓ Git репозиторий уже существует"
fi

# 2. Создание веток
CURRENT_BRANCH=$(git branch --show-current 2>/dev/null || echo "")

if [ -z "$CURRENT_BRANCH" ]; then
    # Создаем ветку main
    git checkout -b main
    CURRENT_BRANCH="main"
fi

# Проверяем наличие ветки develop
if ! git show-ref --verify --quiet refs/heads/develop; then
    log "Создание ветки develop..."
    git checkout -b develop
    git checkout main
    log "✓ Ветка develop создана"
else
    log "✓ Ветка develop уже существует"
    git checkout main
fi

# 3. Создание директории для бэкапов
mkdir -p backups
log "✓ Директория для бэкапов создана"

# 4. Делаем скрипты исполняемыми
log "Установка прав на выполнение скриптов..."
chmod +x scripts/*.sh 2>/dev/null || true
chmod +x START_BOT.sh 2>/dev/null || true
log "✓ Права установлены"

log ""
log "=========================================="
log "✓ Инициализация завершена!"
log "=========================================="
log ""
log "Текущая ветка: $(git branch --show-current)"
log ""
log "Следующие шаги:"
log "1. Если еще не добавлен remote, выполните:"
log "   git remote add origin <url_вашего_репозитория>"
log ""
log "2. Отправьте ветки на сервер:"
log "   git push -u origin main"
log "   git push -u origin develop"
log ""
log "3. На локальном компьютере:"
log "   git clone <url_репозитория>"
log "   git checkout develop"
log ""
log "4. Прочитайте WORKFLOW.md для понимания процесса"
log "=========================================="










