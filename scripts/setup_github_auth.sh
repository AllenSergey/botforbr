#!/bin/bash

# Скрипт настройки аутентификации GitHub для приватного репозитория
# Использование: ./scripts/setup_github_auth.sh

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

cd "$PROJECT_DIR" || error "Не удалось перейти в директорию проекта"

log "=========================================="
log "Настройка аутентификации GitHub"
log "=========================================="
log ""
log "Для приватного репозитория нужна аутентификация."
log ""
log "Выберите способ:"
log "1. Personal Access Token (PAT) - рекомендуется"
log "2. SSH ключи"
log ""
read -p "Ваш выбор (1 или 2): " choice

case $choice in
    1)
        log ""
        log "Настройка через Personal Access Token..."
        log ""
        log "1. Создайте токен на GitHub:"
        log "   https://github.com/settings/tokens"
        log "   → Generate new token (classic)"
        log "   → Выберите права: repo (все права)"
        log "   → Скопируйте токен"
        log ""
        read -p "Введите ваш GitHub username: " GITHUB_USER
        read -sp "Введите ваш Personal Access Token: " GITHUB_TOKEN
        echo ""
        
        if [ -z "$GITHUB_USER" ] || [ -z "$GITHUB_TOKEN" ]; then
            error "Username и Token обязательны!"
        fi
        
        # Настраиваем URL с токеном
        git remote set-url origin "https://${GITHUB_USER}:${GITHUB_TOKEN}@github.com/AllenSergey/botforbr.git"
        
        # Настраиваем credential helper для сохранения
        git config credential.helper store
        
        log ""
        log "✓ Аутентификация настроена!"
        log ""
        log "Проверяем подключение..."
        git ls-remote origin > /dev/null 2>&1 && log "✓ Подключение успешно!" || warning "Не удалось подключиться. Проверьте токен."
        ;;
        
    2)
        log ""
        log "Настройка через SSH ключи..."
        log ""
        
        # Проверяем наличие SSH ключа
        if [ ! -f ~/.ssh/id_rsa.pub ] && [ ! -f ~/.ssh/id_ed25519.pub ]; then
            log "SSH ключ не найден. Создаем новый..."
            read -p "Введите email для SSH ключа: " SSH_EMAIL
            
            if [ -z "$SSH_EMAIL" ]; then
                error "Email обязателен!"
            fi
            
            ssh-keygen -t ed25519 -C "$SSH_EMAIL" -f ~/.ssh/id_ed25519 -N ""
            log "✓ SSH ключ создан!"
        fi
        
        # Определяем какой ключ использовать
        if [ -f ~/.ssh/id_ed25519.pub ]; then
            SSH_KEY=$(cat ~/.ssh/id_ed25519.pub)
            KEY_FILE=~/.ssh/id_ed25519.pub
        elif [ -f ~/.ssh/id_rsa.pub ]; then
            SSH_KEY=$(cat ~/.ssh/id_rsa.pub)
            KEY_FILE=~/.ssh/id_rsa.pub
        else
            error "SSH ключ не найден!"
        fi
        
        log ""
        log "Ваш публичный SSH ключ:"
        echo "$SSH_KEY"
        log ""
        log "Скопируйте этот ключ и добавьте на GitHub:"
        log "https://github.com/settings/ssh/new"
        log ""
        read -p "Нажмите Enter после добавления ключа на GitHub..."
        
        # Меняем URL на SSH
        git remote set-url origin git@github.com:AllenSergey/botforbr.git
        
        # Добавляем GitHub в known_hosts
        mkdir -p ~/.ssh
        ssh-keyscan github.com >> ~/.ssh/known_hosts 2>/dev/null || true
        
        log ""
        log "Проверяем подключение..."
        ssh -T git@github.com 2>&1 | grep -q "successfully authenticated" && log "✓ SSH подключение успешно!" || warning "Проверьте SSH ключ на GitHub"
        ;;
        
    *)
        error "Неверный выбор!"
        ;;
esac

log ""
log "=========================================="
log "Теперь можно отправить код:"
log "  git push -u origin main"
log "  git push -u origin develop"
log "=========================================="










