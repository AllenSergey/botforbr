# 🔐 Настройка GitHub для приватного репозитория

## Вариант 1: Personal Access Token (рекомендуется)

### Шаг 1: Создайте токен на GitHub

1. Перейдите на: https://github.com/settings/tokens
2. Нажмите **"Generate new token"** → **"Generate new token (classic)"**
3. Назовите токен (например: "BRHelper Server")
4. Выберите срок действия (рекомендуется: 90 дней или No expiration)
5. Выберите права: **repo** (все права на репозитории)
6. Нажмите **"Generate token"**
7. **ВАЖНО:** Скопируйте токен сразу (он больше не будет показан!)

### Шаг 2: Настройте на сервере

```bash
cd /home/user1/sites/brhelper

# Запустите скрипт настройки
./scripts/setup_github_auth.sh

# Выберите вариант 1 (Personal Access Token)
# Введите ваш GitHub username
# Введите токен
```

Или вручную:

```bash
cd /home/user1/sites/brhelper

# Замените USERNAME и TOKEN на ваши данные
git remote set-url origin https://USERNAME:TOKEN@github.com/AllenSergey/blackhelper.git

# Сохраним credentials
git config credential.helper store

# Проверка
git ls-remote origin
```

### Шаг 3: Отправьте код

```bash
git push -u origin main
git push -u origin develop
```

---

## Вариант 2: SSH ключи

### Шаг 1: Создайте SSH ключ (если еще нет)

```bash
# Проверьте, есть ли уже ключ
ls -la ~/.ssh/id_*.pub

# Если нет, создайте новый
ssh-keygen -t ed25519 -C "ваш_email@example.com"
# Нажмите Enter для всех вопросов (или укажите пароль)
```

### Шаг 2: Добавьте ключ на GitHub

```bash
# Покажите ваш публичный ключ
cat ~/.ssh/id_ed25519.pub
# или
cat ~/.ssh/id_rsa.pub
```

1. Скопируйте вывод команды выше
2. Перейдите на: https://github.com/settings/ssh/new
3. Вставьте ключ в поле "Key"
4. Нажмите **"Add SSH key"**

### Шаг 3: Настройте на сервере

```bash
cd /home/user1/sites/brhelper

# Используйте SSH URL
git remote set-url origin git@github.com:AllenSergey/blackhelper.git

# Добавьте GitHub в known_hosts
ssh-keyscan github.com >> ~/.ssh/known_hosts

# Проверка
ssh -T git@github.com
# Должно показать: "Hi AllenSergey! You've successfully authenticated..."
```

### Шаг 4: Отправьте код

```bash
git push -u origin main
git push -u origin develop
```

---

## 🔒 Безопасность

### Для Personal Access Token:

- **Никогда не коммитьте токен в код!**
- Токен хранится в `~/.git-credentials` (защищен правами доступа)
- Используйте токен только на сервере
- Если токен скомпрометирован, сразу удалите его на GitHub

### Для SSH ключей:

- Приватный ключ (`~/.ssh/id_ed25519`) должен иметь права `600`
- Никогда не делитесь приватным ключом
- Используйте пароль для SSH ключа (если возможно)

---

## ✅ Проверка настройки

После настройки проверьте:

```bash
cd /home/user1/sites/brhelper

# Для HTTPS с токеном:
git ls-remote origin

# Для SSH:
ssh -T git@github.com
```

Если все работает, вы увидите список веток или сообщение об успешной аутентификации.

---

## 🚀 После настройки

Отправьте код на GitHub:

```bash
cd /home/user1/sites/brhelper

# Отправьте main (продакшн)
git checkout main
git push -u origin main

# Отправьте develop (разработка)
git checkout develop
git push -u origin develop
```

Теперь можно клонировать репозиторий на локальный компьютер!










