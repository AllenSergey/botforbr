# 🔐 Настройка GitHub на локальном компьютере

## Проблема
GitHub больше не поддерживает пароли для HTTPS. Нужен **Personal Access Token**.

## Решение

### Вариант 1: Использовать Personal Access Token (рекомендуется)

#### Шаг 1: Создайте токен на GitHub

1. Перейдите: https://github.com/settings/tokens
2. Нажмите **"Generate new token"** → **"Generate new token (classic)"**
3. Назовите токен (например: "BRHelper Local")
4. Выберите срок действия
5. Выберите права: **repo** (все права на репозитории)
6. Нажмите **"Generate token"**
7. **ВАЖНО:** Скопируйте токен сразу!

#### Шаг 2: Клонируйте репозиторий с токеном

```bash
# Используйте токен вместо пароля
git clone https://github.com/AllenSergey/blackhelper.git brhelper
# Username: ваш_github_username (например: AllenSergey)
# Password: вставьте токен (не пароль!)
```

Или используйте токен прямо в URL:

```bash
git clone https://ВАШ_USERNAME:ВАШ_ТОКЕН@github.com/AllenSergey/blackhelper.git brhelper
```

#### Шаг 3: Сохраните credentials (чтобы не вводить каждый раз)

```bash
cd brhelper

# На macOS/Linux:
git config credential.helper store

# На Windows:
git config credential.helper wincred
```

Теперь при следующем `git push` или `git pull` токен сохранится.

---

### Вариант 2: Использовать SSH (альтернатива)

#### Шаг 1: Создайте SSH ключ (если еще нет)

```bash
# Проверьте, есть ли уже ключ
ls -la ~/.ssh/id_*.pub

# Если нет, создайте новый
ssh-keygen -t ed25519 -C "serega.senatoroff@yandex.ru"
# Нажмите Enter для всех вопросов
```

#### Шаг 2: Покажите публичный ключ

```bash
cat ~/.ssh/id_ed25519.pub
# или
cat ~/.ssh/id_rsa.pub
```

#### Шаг 3: Добавьте ключ на GitHub

1. Скопируйте вывод команды выше
2. Перейдите: https://github.com/settings/ssh/new
3. Вставьте ключ
4. Нажмите **"Add SSH key"**

#### Шаг 4: Клонируйте через SSH

```bash
git clone git@github.com:AllenSergey/blackhelper.git brhelper
```

---

## ✅ После успешного клонирования

```bash
cd brhelper

# Переключитесь на ветку develop
git checkout develop

# Создайте .env.local
cp .env.example .env.local

# Отредактируйте .env.local
# Укажите тестовый токен бота и ENVIRONMENT=local
```

---

## 🔒 Безопасность

- **Никогда не коммитьте токен в код!**
- Токен хранится локально в `~/.git-credentials` (защищен)
- Если токен скомпрометирован, удалите его на GitHub










