# 🚀 Настройка локальной разработки - Пошаговая инструкция

## Шаг 1: Переключитесь на ветку develop

```bash
cd brhelper
git checkout develop
```

## Шаг 2: Создайте файл .env.local

```bash
cp .env.example .env.local
```

## Шаг 3: Отредактируйте .env.local

Откройте файл `.env.local` в любом редакторе (nano, vim, VS Code и т.д.):

```bash
# На Mac можно использовать:
nano .env.local
# или
open -a TextEdit .env.local
# или в VS Code:
code .env.local
```

**Укажите следующие параметры:**

```env
# Локальная разработка
ENVIRONMENT=local
BOT_TOKEN=ваш_тестовый_токен_бота
DATABASE_PATH=database_test.db
WEBAPP_URL=http://localhost:8003
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

## Шаг 4: Получите тестовый токен бота

1. Откройте Telegram
2. Найдите бота **@BotFather**
3. Отправьте команду `/newbot`
4. Следуйте инструкциям:
   - Придумайте имя бота (например: "BRHelper Test Bot")
   - Придумайте username (например: "brhelper_test_bot")
5. Скопируйте токен (выглядит как: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)
6. Вставьте токен в `.env.local` вместо `ваш_тестовый_токен_бота`

## Шаг 5: Установите зависимости (если нужно)

```bash
# Проверьте, установлен ли Python 3
python3 --version

# Установите зависимости
pip3 install -r requirements.txt

# Или если используете venv:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Шаг 6: Запустите тестовую версию

```bash
# Установите переменную окружения
export ENVIRONMENT=local

# Запустите бота
python3 main.py
```

Вы должны увидеть сообщения о запуске бота. Если все работает, бот будет отвечать на команды в Telegram!

## Шаг 7: Остановка бота

Нажмите `Ctrl+C` в терминале, где запущен бот.

---

## ✅ Проверка настройки

После запуска проверьте:

1. Бот отвечает в Telegram на команду `/start`
2. В директории создался файл `database_test.db` (тестовая БД)
3. Логи показывают успешный запуск

---

## 🔄 Ежедневная работа

```bash
# 1. Получите последние изменения
git pull origin develop

# 2. Запустите тестовую версию
export ENVIRONMENT=local
python3 main.py

# 3. Внесите изменения и протестируйте

# 4. Когда готово - закоммитьте
git add .
git commit -m "Описание изменений"
git push origin develop

# 5. Деплой на сервер (когда все протестировано)
# Отредактируйте scripts/deploy_from_local.sh с вашим сервером
./scripts/deploy_from_local.sh user1@ваш_сервер
```

---

## 🐛 Решение проблем

### Бот не запускается

```bash
# Проверьте токен
cat .env.local | grep BOT_TOKEN

# Проверьте логи (если есть)
tail -20 bot_local.log
```

### Ошибки с зависимостями

```bash
# Обновите pip
pip3 install --upgrade pip

# Переустановите зависимости
pip3 install -r requirements.txt --force-reinstall
```

### Ошибки с базой данных

```bash
# Удалите тестовую БД и создайте заново
rm database_test.db
export ENVIRONMENT=local
python3 main.py  # БД создастся автоматически
```

---

## 📝 Важно

- **Никогда не коммитьте `.env.local`** - он уже в `.gitignore`
- **Используйте тестового бота** для локальной разработки
- **Работайте в ветке develop**, в main только стабильный код
- **Всегда тестируйте локально** перед деплоем на сервер










