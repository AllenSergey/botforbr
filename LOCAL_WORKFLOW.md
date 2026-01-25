# 🔄 Работа с проектом локально и синхронизация с сервером

## 📋 Алгоритм действий

### Шаг 1: Клонирование проекта на локальный ПК

```bash
# 1. Создайте токен на GitHub (если еще нет)
# Перейдите: https://github.com/settings/tokens
# Создайте токен с правами "repo"

# 2. Клонируйте репозиторий
git clone https://github.com/AllenSergey/botforbr.git brhelper
cd brhelper

# 3. Настройте сохранение credentials (чтобы не вводить токен каждый раз)
git config credential.helper store

# При первом push/pull вас попросят ввести:
# Username: AllenSergey
# Password: ваш_токен_github
```

### Шаг 2: Настройка локального окружения

```bash
# 1. Переключитесь на ветку develop (для разработки)
git checkout develop

# 2. Создайте локальный конфиг (если есть .env.example)
cp .env.example .env.local

# 3. Отредактируйте .env.local:
# - Укажите тестовый токен бота (можно создать через @BotFather)
# - Установите ENVIRONMENT=local
# - Установите DATABASE_PATH=database_test.db
```

### Шаг 3: Ежедневная работа (локально)

```bash
# 1. Получите последние изменения с GitHub
git pull origin develop

# 2. Внесите изменения в код (редактируйте файлы)

# 3. Протестируйте локально (если нужно)
python3 main.py

# 4. Добавьте изменения в Git
git add .

# 5. Создайте коммит
git commit -m "Описание ваших изменений"

# 6. Отправьте на GitHub
git push origin develop
```

### Шаг 4: Получение изменений на сервере

**Вариант A: Автоматический (через скрипт деплоя)**

```bash
# На сервере выполните:
cd /home/user1/sites/brhelper
./scripts/deploy_prod.sh
```

**Вариант B: Вручную**

```bash
# 1. Подключитесь к серверу
ssh user1@ваш_сервер

# 2. Перейдите в директорию проекта
cd /home/user1/sites/brhelper

# 3. Получите изменения с GitHub
git pull origin main

# 4. Перезапустите бота (если нужно)
./restart_services.sh
# или
./START_BOT.sh
```

---

## 🔄 Полный цикл работы

### Сценарий: Вы сделали изменения локально и хотите их на сервере

```bash
# НА ЛОКАЛЬНОМ КОМПЬЮТЕРЕ:

# 1. Убедитесь, что все изменения закоммичены
git status

# 2. Если есть незакоммиченные изменения:
git add .
git commit -m "Мои изменения"
git push origin develop

# 3. Смержите develop в main (если хотите сразу в продакшн)
git checkout main
git merge develop
git push origin main

# НА СЕРВЕРЕ:

# 4. Подключитесь к серверу
ssh user1@ваш_сервер

# 5. Получите изменения
cd /home/user1/sites/brhelper
git pull origin main

# 6. Перезапустите бота
./restart_services.sh
```

---

## 📝 Рекомендуемый workflow

### Для разработки новых функций:

1. **Локально:** Работайте в ветке `develop`
   ```bash
   git checkout develop
   git pull origin develop
   # Вносите изменения
   git add .
   git commit -m "Новая функция"
   git push origin develop
   ```

2. **На сервере:** Протестируйте в develop (если нужно)
   ```bash
   cd /home/user1/sites/brhelper
   git checkout develop
   git pull origin develop
   # Тестируйте
   ```

3. **В продакшн:** Когда все готово, смержите в main
   ```bash
   # Локально или на сервере:
   git checkout main
   git merge develop
   git push origin main
   
   # На сервере:
   git pull origin main
   ./restart_services.sh
   ```

---

## 🛠️ Полезные команды

### На локальном компьютере:

```bash
# Проверить статус
git status

# Посмотреть изменения
git diff

# Посмотреть историю коммитов
git log --oneline -10

# Отменить локальные изменения (если что-то пошло не так)
git checkout -- .

# Создать новую ветку для фичи
git checkout -b feature/название_фичи
```

### На сервере:

```bash
# Проверить статус Git
git status

# Посмотреть последние коммиты
git log --oneline -5

# Получить изменения с GitHub
git pull origin main

# Проверить, какие файлы изменены
git diff HEAD
```

---

## ⚠️ Важные моменты

1. **Всегда делайте `git pull` перед началом работы** - чтобы получить последние изменения
2. **Тестируйте локально** перед отправкой на сервер
3. **Используйте осмысленные сообщения коммитов** - это поможет понять, что было изменено
4. **Не коммитьте файлы с секретами** (.env.local, токены и т.д.)
5. **Работайте в ветке develop** для разработки, в main только стабильный код

---

## 🚨 Если что-то пошло не так

### Отменить локальные изменения:

```bash
# Отменить все незакоммиченные изменения
git checkout -- .

# Или отменить конкретный файл
git checkout -- имя_файла.py
```

### Откатить последний коммит (если еще не запушен):

```bash
git reset --soft HEAD~1  # Отменить коммит, но оставить изменения
git reset --hard HEAD~1  # Отменить коммит и удалить изменения
```

### На сервере - откатиться к предыдущей версии:

```bash
cd /home/user1/sites/brhelper

# Посмотреть историю
git log --oneline -10

# Откатиться к нужному коммиту
git checkout <hash_коммита>

# Или вернуться к последней версии main
git checkout main
git reset --hard origin/main
```

---

## 📞 Быстрая справка

**Клонировать проект:**
```bash
git clone https://github.com/AllenSergey/botforbr.git brhelper
```

**Отправить изменения на GitHub:**
```bash
git add .
git commit -m "Описание"
git push origin develop  # или main
```

**Получить изменения на сервере:**
```bash
git pull origin main
./restart_services.sh
```
