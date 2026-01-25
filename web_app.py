from fastapi import FastAPI, Request, Form, HTTPException, File, UploadFile, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, FileResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from contextlib import asynccontextmanager
import uvicorn
import os
import shutil
import uuid
import logging
import httpx
from typing import Optional
from database import db
from config import IMAGE_DIR, CRAFT_IMAGES_DIR, BOT_TOKEN, ADMIN_USERNAME, ADMIN_PASSWORD
from time_utils import moscow_now

logger = logging.getLogger(__name__)

# Глобальная переменная для хранения экземпляра бота
bot_instance = None

# Настройка HTTP Basic Auth
security = HTTPBasic()


def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    """Проверка авторизации администратора"""
    if credentials.username != ADMIN_USERNAME or credentials.password != ADMIN_PASSWORD:
        raise HTTPException(
            status_code=401,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def get_bot_instance():
    """Получить или создать экземпляр бота"""
    global bot_instance
    if not bot_instance and BOT_TOKEN:
        try:
            from aiogram import Bot
            bot_instance = Bot(token=BOT_TOKEN)
            logger.info("Бот инициализирован для отправки уведомлений")
        except Exception as e:
            logger.error(f"Ошибка при инициализации бота: {e}", exc_info=True)
    return bot_instance


async def cleanup_expired_links_loop():
    """Цикл автоматического удаления истекших ссылок"""
    import asyncio
    logger.info("Запущен цикл автоматического удаления истекших ссылок (проверка каждые 60 минут)")
    
    while True:
        try:
            deleted_count = await db.delete_expired_verification_links()
            if deleted_count > 0:
                logger.info(f"Автоматически удалено {deleted_count} истекших ссылок")
            await asyncio.sleep(60 * 60)  # Проверка каждый час
        except Exception as e:
            logger.error(f"Ошибка в цикле удаления истекших ссылок: {e}", exc_info=True)
            await asyncio.sleep(60)  # При ошибке ждем минуту перед повтором


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация при запуске и очистка при остановке"""
    import asyncio
    # Инициализация базы данных при запуске
    await db.init_db()
    
    # Запускаем задачу автоматического удаления ссылок
    cleanup_task = asyncio.create_task(cleanup_expired_links_loop())
    logger.info("Задача автоматического удаления ссылок запущена")
    
    yield
    
    # Очистка при остановке
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="BRHelper Admin Panel", lifespan=lifespan)

# Настройка шаблонов
templates = Jinja2Templates(directory="templates")

# Добавляем фильтр для проверки URL
def is_url(path):
    """Проверяет, является ли путь URL"""
    if not path:
        return False
    return path.startswith('http://') or path.startswith('https://')

def convert_yandex_disk_url(url: str) -> str:
    """Преобразует ссылку Yandex Disk в формат для прямого доступа к изображению"""
    if not url:
        return url
    
    # Если это ссылка Yandex Disk вида https://disk.yandex.ru/i/...
    if 'disk.yandex.ru/i/' in url:
        # Извлекаем ID файла
        file_id = url.split('/i/')[-1].split('?')[0]
        # Используем прокси-эндпоинт нашего сервера
        return f"/proxy-image?url={url}"
    
    # Если это уже формат /d/, также используем прокси
    if 'disk.yandex.ru/d/' in url:
        return f"/proxy-image?url={url}"
    
    return url

templates.env.filters['is_url'] = is_url
templates.env.filters['convert_yandex_url'] = convert_yandex_disk_url

# Статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# Middleware для проверки авторизации
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """Проверка авторизации для всех роутов, кроме статических файлов"""
    # Пропускаем статические файлы, прокси изображений и страницу проверки кейсов
    if request.url.path.startswith("/static/") or \
       request.url.path.startswith("/uploads/") or \
       request.url.path.startswith("/proxy-image") or \
       request.url.path.startswith("/case-verify"):
        return await call_next(request)
    
    # Проверяем авторизацию для остальных роутов
    authorization = request.headers.get("Authorization")
    if not authorization:
        return HTMLResponse(
            content='<html><body><h1>401 Unauthorized</h1><p>Требуется авторизация</p></body></html>',
            status_code=401,
            headers={"WWW-Authenticate": "Basic realm=\"Admin Panel\""}
        )
    
    try:
        import base64
        auth_type, credentials = authorization.split(" ", 1)
        if auth_type.lower() != "basic":
            raise ValueError("Only Basic auth supported")
        
        decoded = base64.b64decode(credentials).decode("utf-8")
        username, password = decoded.split(":", 1)
        
        if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
            return HTMLResponse(
                content='<html><body><h1>401 Unauthorized</h1><p>Неверное имя пользователя или пароль</p></body></html>',
                status_code=401,
                headers={"WWW-Authenticate": "Basic realm=\"Admin Panel\""}
            )
    except Exception as e:
        logger.warning(f"Ошибка проверки авторизации: {e}")
        return HTMLResponse(
            content='<html><body><h1>401 Unauthorized</h1><p>Ошибка авторизации</p></body></html>',
            status_code=401,
            headers={"WWW-Authenticate": "Basic realm=\"Admin Panel\""}
        )
    
    return await call_next(request)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница с списком бизнесов"""
    businesses = await db.get_all_businesses()
    types = await db.get_business_types()
    
    # Обрабатываем businesses для корректного отображения изображений
    processed_businesses = []
    for business in businesses:
        business_dict = dict(business)
        # Добавляем флаг для определения типа изображения
        image_path = business_dict.get('image_path')
        if image_path:
            # Проверяем, является ли путь URL
            is_url_flag = is_url(image_path)
            business_dict['is_image_url'] = is_url_flag
            
            # Преобразуем URL Yandex Disk в рабочий формат
            if is_url_flag:
                business_dict['image_path'] = convert_yandex_disk_url(image_path)
        else:
            business_dict['is_image_url'] = False
        processed_businesses.append(business_dict)
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "businesses": processed_businesses,
        "types": types
    })


@app.get("/add-business", response_class=HTMLResponse)
async def add_business_page(request: Request):
    """Страница добавления бизнеса"""
    types = await db.get_business_types()
    return templates.TemplateResponse("add_business.html", {
        "request": request,
        "types": types
    })


@app.post("/add-business")
async def add_business(
    request: Request,
    name: str = Form(...),
    info: str = Form(...),
    business_type: str = Form("unique"),
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None)
):
    """Добавить бизнес"""
    form_data = await request.form()
    
    is_unique = (business_type == "unique")
    
    # Получаем type_id и number из формы, обрабатываем пустые значения
    type_id_str = form_data.get("type_id", "").strip() if form_data.get("type_id") else ""
    number_str = form_data.get("number", "").strip() if form_data.get("number") else ""
    
    # Преобразуем пустые строки в None и затем в int
    type_id_int = None
    if type_id_str:
        try:
            type_id_int = int(type_id_str)
        except (ValueError, TypeError):
            type_id_int = None
    
    number_int = None
    if number_str:
        try:
            number_int = int(number_str)
        except (ValueError, TypeError):
            number_int = None
    
    if not is_unique and not type_id_int:
        raise HTTPException(status_code=400, detail="Необходимо выбрать тип бизнеса")
    
    image_path = None
    # Приоритет: URL > загруженный файл
    if image_url and image_url.strip():
        # Используем URL
        image_path = image_url.strip()
    elif image and image.filename:
        # Сохраняем изображение
        file_extension = os.path.splitext(image.filename)[1]
        # Генерируем уникальное имя файла
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(IMAGE_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"business_images/{filename}"
    
    await db.add_business(
        name=name,
        info=info,
        type_id=type_id_int if not is_unique else None,
        number=number_int if not is_unique else None,
        is_unique=is_unique,
        image_path=image_path
    )
    
    return RedirectResponse(url="/", status_code=303)


@app.get("/edit-business/{business_id}", response_class=HTMLResponse)
async def edit_business_page(request: Request, business_id: int):
    """Страница редактирования бизнеса"""
    business = await db.get_business_info(business_id)
    if not business:
        raise HTTPException(status_code=404, detail="Бизнес не найден")
    
    # Обрабатываем business для корректного отображения изображения
    business_dict = dict(business)
    image_path = business_dict.get('image_path')
    if image_path:
        is_url_flag = is_url(image_path)
        business_dict['is_image_url'] = is_url_flag
        # Преобразуем URL Yandex Disk в рабочий формат
        if is_url_flag:
            business_dict['image_path'] = convert_yandex_disk_url(image_path)
    else:
        business_dict['is_image_url'] = False
    
    types = await db.get_business_types()
    return templates.TemplateResponse("edit_business.html", {
        "request": request,
        "business": business_dict,
        "types": types
    })


@app.post("/edit-business/{business_id}")
async def edit_business(
    business_id: int,
    request: Request,
    name: str = Form(...),
    info: str = Form(...),
    business_type: str = Form("unique"),
    image: Optional[UploadFile] = File(None),
    delete_image: Optional[str] = Form(None),
    image_url: Optional[str] = Form(None)
):
    """Обновить бизнес"""
    form_data = await request.form()
    
    is_unique = (business_type == "unique")
    
    # Получаем type_id и number из формы, обрабатываем пустые значения
    type_id_str = form_data.get("type_id", "").strip() if form_data.get("type_id") else ""
    number_str = form_data.get("number", "").strip() if form_data.get("number") else ""
    
    # Преобразуем пустые строки в None и затем в int
    type_id_int = None
    if type_id_str:
        try:
            type_id_int = int(type_id_str)
        except (ValueError, TypeError):
            type_id_int = None
    
    number_int = None
    if number_str:
        try:
            number_int = int(number_str)
        except (ValueError, TypeError):
            number_int = None
    
    if not is_unique and not type_id_int:
        raise HTTPException(status_code=400, detail="Необходимо выбрать тип бизнеса")
    
    # Получаем текущий бизнес для сохранения image_path
    current_business = await db.get_business_info(business_id)
    image_path = current_business.get('image_path') if current_business else None
    
    # Удаляем изображение, если запрошено
    if delete_image == "on":
        if image_path:
            # Удаляем только локальные файлы
            if not (image_path.startswith('http://') or image_path.startswith('https://')):
                file_path = os.path.join("uploads", image_path)
                if os.path.exists(file_path):
                    os.remove(file_path)
        image_path = None
    
    # Приоритет: URL > загруженный файл > текущее изображение
    if image_url and image_url.strip():
        # Используем URL
        image_path = image_url.strip()
    elif image and image.filename:
        # Загружаем новое изображение
        # Удаляем старое изображение, если это локальный файл
        if image_path and not (image_path.startswith('http://') or image_path.startswith('https://')):
            old_file_path = os.path.join("uploads", image_path)
            if os.path.exists(old_file_path):
                os.remove(old_file_path)
        
        # Сохраняем новое изображение
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(IMAGE_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"business_images/{filename}"
    # Если ничего не указано, image_path остается прежним
    
    success = await db.update_business(
        business_id=business_id,
        name=name,
        info=info,
        type_id=type_id_int if not is_unique else None,
        number=number_int if not is_unique else None,
        is_unique=is_unique,
        image_path=image_path
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Бизнес не найден")
    
    return RedirectResponse(url="/", status_code=303)


@app.post("/delete-business/{business_id}")
async def delete_business(business_id: int):
    """Удалить бизнес"""
    # Получаем информацию о бизнесе перед удалением
    business = await db.get_business_info(business_id)
    
    success = await db.delete_business(business_id)
    if not success:
        raise HTTPException(status_code=404, detail="Бизнес не найден")
    
    # Удаляем изображение, если оно есть
    if business and business.get('image_path'):
        image_path = business['image_path']
        # Удаляем только локальные файлы
        if not (image_path.startswith('http://') or image_path.startswith('https://')):
            local_path = os.path.join("uploads", image_path)
            if os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except:
                    pass
    
    return RedirectResponse(url="/", status_code=303)


# Роуты для материалов крафта
@app.get("/craft-materials", response_class=HTMLResponse)
async def craft_materials_page(request: Request):
    """Страница управления материалами для крафта"""
    materials = await db.get_all_craft_materials()
    return templates.TemplateResponse("craft_materials.html", {
        "request": request,
        "materials": materials
    })


@app.get("/add-craft-material", response_class=HTMLResponse)
async def add_craft_material_page(request: Request):
    """Страница добавления материала для крафта"""
    return templates.TemplateResponse("add_craft_material.html", {
        "request": request
    })


@app.post("/add-craft-material")
async def add_craft_material(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    location_info: str = Form(""),
    image: Optional[UploadFile] = File(None)
):
    """Добавить материал для крафта"""
    image_path = None
    if image and image.filename:
        # Сохраняем изображение
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(CRAFT_IMAGES_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"craft_images/{filename}"
    
    await db.add_craft_material(
        name=name.strip(),
        description=description.strip(),
        location_info=location_info.strip(),
        image_path=image_path
    )
    
    return RedirectResponse(url="/craft-materials", status_code=303)


@app.get("/edit-craft-material/{material_id}", response_class=HTMLResponse)
async def edit_craft_material_page(request: Request, material_id: int):
    """Страница редактирования материала для крафта"""
    material = await db.get_craft_material_by_id(material_id)
    if not material:
        raise HTTPException(status_code=404, detail="Материал не найден")
    
    return templates.TemplateResponse("edit_craft_material.html", {
        "request": request,
        "material": material
    })


@app.post("/edit-craft-material/{material_id}")
async def edit_craft_material(
    material_id: int,
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    location_info: str = Form(""),
    image: Optional[UploadFile] = File(None),
    delete_image: Optional[str] = Form(None)
):
    """Обновить материал для крафта"""
    material = await db.get_craft_material_by_id(material_id)
    if not material:
        raise HTTPException(status_code=404, detail="Материал не найден")
    
    image_path = material.get('image_path')
    
    # Удаление изображения
    if delete_image:
        if image_path:
            old_image_path = os.path.join("uploads", image_path)
            if os.path.exists(old_image_path):
                try:
                    os.remove(old_image_path)
                except:
                    pass
        image_path = None
    
    # Загрузка нового изображения
    if image and image.filename:
        # Удаляем старое изображение, если есть
        if image_path:
            old_image_path = os.path.join("uploads", image_path)
            if os.path.exists(old_image_path):
                try:
                    os.remove(old_image_path)
                except:
                    pass
        
        # Сохраняем новое изображение
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(CRAFT_IMAGES_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"craft_images/{filename}"
    
    success = await db.update_craft_material(
        material_id=material_id,
        name=name.strip(),
        description=description.strip(),
        location_info=location_info.strip(),
        image_path=image_path
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Материал не найден")
    
    return RedirectResponse(url="/craft-materials", status_code=303)


@app.post("/delete-craft-material/{material_id}")
async def delete_craft_material(material_id: int):
    """Удалить материал для крафта"""
    success = await db.delete_craft_material(material_id)
    if not success:
        raise HTTPException(status_code=404, detail="Материал не найден")
    
    return RedirectResponse(url="/craft-materials", status_code=303)


# Роуты для скинов
@app.get("/skins", response_class=HTMLResponse)
async def skins_page(request: Request):
    """Страница управления скинами"""
    skins = await db.get_all_skins()
    return templates.TemplateResponse("skins.html", {
        "request": request,
        "skins": skins
    })


@app.get("/add-skin", response_class=HTMLResponse)
async def add_skin_page(request: Request):
    """Страница добавления скина"""
    return templates.TemplateResponse("add_skin.html", {
        "request": request
    })


@app.post("/add-skin")
async def add_skin(
    internal_id: int = Form(...),
    model_id: int = Form(...),
    name: str = Form(...),
    description: str = Form(""),
    rarity: int = Form(0),
    trade_max_price: int = Form(0)
):
    """Добавить скин"""
    await db.add_skin({
        'internalId': internal_id,
        'modelId': model_id,
        'name': name.strip(),
        'description': description.strip(),
        'rarity': rarity,
        'tradeMaxPrice': trade_max_price
    })
    return RedirectResponse(url="/skins", status_code=303)


@app.get("/edit-skin/{internal_id}", response_class=HTMLResponse)
async def edit_skin_page(request: Request, internal_id: int):
    """Страница редактирования скина"""
    skin = await db.get_skin_by_id(internal_id)
    if not skin:
        raise HTTPException(status_code=404, detail="Скин не найден")
    
    return templates.TemplateResponse("edit_skin.html", {
        "request": request,
        "skin": skin
    })


@app.post("/edit-skin/{internal_id}")
async def edit_skin(
    internal_id: int,
    model_id: int = Form(...),
    name: str = Form(...),
    description: str = Form(""),
    rarity: int = Form(0),
    trade_max_price: int = Form(0)
):
    """Обновить скин"""
    success = await db.update_skin(
        internal_id=internal_id,
        model_id=model_id,
        name=name.strip(),
        description=description.strip(),
        rarity=rarity,
        trade_max_price=trade_max_price
    )
    if not success:
        raise HTTPException(status_code=404, detail="Скин не найден")
    
    return RedirectResponse(url="/skins", status_code=303)


@app.post("/delete-skin/{internal_id}")
async def delete_skin(internal_id: int):
    """Удалить скин"""
    success = await db.delete_skin(internal_id)
    if not success:
        raise HTTPException(status_code=404, detail="Скин не найден")
    
    return RedirectResponse(url="/skins", status_code=303)


# Роуты для статистики
@app.get("/stats", response_class=HTMLResponse)
async def stats_page(request: Request):
    """Страница статистики"""
    stats = await db.get_users_stats_by_period()
    daily_stats = await db.get_daily_activity_stats(days=30)
    
    return templates.TemplateResponse("stats.html", {
        "request": request,
        "stats": stats,
        "daily_stats": daily_stats
    })


@app.get("/api/stats", response_class=JSONResponse)
async def get_stats_api():
    """API для получения статистики"""
    stats = await db.get_users_stats_by_period()
    daily_stats = await db.get_daily_activity_stats(days=30)
    
    return {
        "stats": stats,
        "daily_stats": daily_stats
    }


# Роуты для статистики онлайна серверов
@app.get("/server-stats", response_class=HTMLResponse)
async def server_stats_page(request: Request):
    """Страница статистики онлайна серверов"""
    return templates.TemplateResponse("server_stats.html", {
        "request": request
    })


@app.get("/api/server-stats", response_class=JSONResponse)
async def get_server_stats_api(period: str = "day", hours: int = 24):
    """API для получения статистики онлайна серверов"""
    if period in ['day', 'week', 'month']:
        stats = await db.get_server_online_stats_by_period(period)
        history = await db.get_total_online_history(
            hours=24 if period == 'day' else (168 if period == 'week' else 720)
        )
    else:
        stats = await db.get_server_online_stats(hours=hours)
        history = await db.get_total_online_history(hours=hours)
    
    # Получаем время последнего обновления
    last_update = await db.get_last_update_time()
    
    return {
        "stats": stats,
        "history": history,
        "last_update": last_update
    }


@app.post("/server-stats/clear")
async def clear_server_stats():
    """Очистить все данные статистики онлайна серверов"""
    success = await db.clear_server_online_stats()
    if not success:
        raise HTTPException(status_code=500, detail="Ошибка при очистке данных")
    return RedirectResponse(url="/server-stats", status_code=303)


@app.get("/types", response_class=HTMLResponse)
async def types_page(request: Request):
    """Страница управления типами бизнесов"""
    types = await db.get_business_types()
    return templates.TemplateResponse("types.html", {
        "request": request,
        "types": types
    })


@app.post("/add-type")
async def add_type(name: str = Form(...)):
    """Добавить тип бизнеса"""
    await db.add_business_type(name)
    return RedirectResponse(url="/types", status_code=303)


@app.post("/delete-type/{type_id}")
async def delete_type(type_id: int):
    """Удалить тип бизнеса"""
    success = await db.delete_business_type(type_id)
    if not success:
        raise HTTPException(status_code=404, detail="Тип не найден")
    return RedirectResponse(url="/types", status_code=303)


@app.get("/edit-type/{type_id}", response_class=HTMLResponse)
async def edit_type_page(request: Request, type_id: int):
    """Страница редактирования типа"""
    type_info = await db.get_business_type_by_id(type_id)
    if not type_info:
        raise HTTPException(status_code=404, detail="Тип не найден")
    
    return templates.TemplateResponse("edit_type.html", {
        "request": request,
        "type_info": type_info
    })


@app.post("/edit-type/{type_id}")
async def edit_type(type_id: int, name: str = Form(...)):
    """Обновить тип бизнеса"""
    success = await db.update_business_type(type_id, name)
    if not success:
        raise HTTPException(status_code=404, detail="Тип не найден")
    return RedirectResponse(url="/types", status_code=303)


# Роуты для расположения бизнесов
@app.get("/business-locations", response_class=HTMLResponse)
async def business_locations_page(request: Request):
    """Страница редактирования расположения бизнесов"""
    locations_text = await db.get_business_locations() or ""
    return templates.TemplateResponse("business_locations.html", {
        "request": request,
        "locations_text": locations_text
    })


@app.post("/business-locations")
async def update_business_locations(locations_text: str = Form(...)):
    """Обновить текст расположения бизнесов"""
    success = await db.update_business_locations(locations_text)
    if not success:
        raise HTTPException(status_code=500, detail="Ошибка при обновлении")
    return RedirectResponse(url="/business-locations", status_code=303)


# Роуты для слива обновления
@app.get("/update-leak", response_class=HTMLResponse)
async def update_leak_page(request: Request):
    """Страница редактирования слива обновления"""
    leak_data = await db.get_update_leak()
    images = await db.get_update_leak_images()
    
    leak_text = leak_data.get('text', '') if leak_data else ''
    
    # Обрабатываем изображения для отображения
    processed_images = []
    for img in images:
        img_dict = dict(img)
        image_path = img_dict.get('image_path')
        img_dict['is_image_url'] = is_url(image_path) if image_path else False
        processed_images.append(img_dict)
    
    return templates.TemplateResponse("update_leak.html", {
        "request": request,
        "leak_text": leak_text,
        "images": processed_images
    })


@app.post("/update-leak")
async def update_update_leak(text: str = Form(...)):
    """Обновить текст слива обновления"""
    success = await db.update_update_leak_text(text)
    if not success:
        raise HTTPException(status_code=500, detail="Ошибка при обновлении")
    return RedirectResponse(url="/update-leak", status_code=303)


@app.post("/update-leak/add-image")
async def add_update_leak_image(
    request: Request,
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    display_order: int = Form(0)
):
    """Добавить изображение для слива обновления"""
    image_path = None
    
    # Приоритет: URL > загруженный файл
    if image_url and image_url.strip():
        image_path = image_url.strip()
    elif image and image.filename:
        # Сохраняем изображение
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(IMAGE_DIR, filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"business_images/{filename}"
    
    if image_path:
        await db.add_update_leak_image(image_path, display_order)
    
    return RedirectResponse(url="/update-leak", status_code=303)


@app.post("/update-leak/delete-image/{image_id}")
async def delete_update_leak_image(image_id: int):
    """Удалить изображение слива обновления"""
    success = await db.delete_update_leak_image(image_id)
    if not success:
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    return RedirectResponse(url="/update-leak", status_code=303)


# Роуты для управления рекламой
@app.get("/advertising", response_class=HTMLResponse)
async def advertising_page(request: Request):
    """Страница управления рекламой"""
    advertising_info = await db.get_advertising_info()
    total_users = await db.get_total_users()
    return templates.TemplateResponse("advertising.html", {
        "request": request,
        "advertising_info": advertising_info,
        "total_users": total_users
    })


@app.post("/advertising/update")
async def update_advertising(
    broadcast_price: Optional[str] = Form(None),
    giveaway_price: Optional[str] = Form(None),
    channel_post_price: Optional[str] = Form(None),
    contact_info: Optional[str] = Form(None)
):
    """Обновить информацию о рекламе"""
    success = await db.update_advertising_info(
        broadcast_price=broadcast_price,
        giveaway_price=giveaway_price,
        channel_post_price=channel_post_price,
        contact_info=contact_info
    )
    if not success:
        raise HTTPException(status_code=500, detail="Ошибка при обновлении")
    return RedirectResponse(url="/advertising", status_code=303)


# Роуты для рассылок
@app.get("/broadcasts", response_class=HTMLResponse)
async def broadcasts_page(request: Request):
    """Страница управления рассылками"""
    broadcasts = await db.get_all_broadcasts()
    
    # Получаем статистику для каждой рассылки
    broadcasts_with_stats = []
    total_users = len(await db.get_all_users_for_broadcast())
    
    for broadcast in broadcasts:
        broadcast_dict = dict(broadcast)
        stats = await db.get_broadcast_statistics(broadcast_dict['id'])
        broadcast_dict['stats'] = stats
        broadcast_dict['total_users'] = total_users
        broadcasts_with_stats.append(broadcast_dict)
    
    return templates.TemplateResponse("broadcasts.html", {
        "request": request,
        "broadcasts": broadcasts_with_stats,
        "total_users": total_users
    })


@app.get("/broadcasts/{broadcast_id}", response_class=HTMLResponse)
async def broadcast_detail_page(request: Request, broadcast_id: int, page: int = 1, per_page: int = 50):
    """Страница детальной информации о рассылке"""
    broadcast = await db.get_broadcast(broadcast_id)
    if not broadcast:
        raise HTTPException(status_code=404, detail="Рассылка не найдена")
    
    stats = await db.get_broadcast_statistics(broadcast_id)
    
    # Пагинация для списка пользователей
    total_users = await db.get_broadcast_users_status_count(broadcast_id)
    offset = (page - 1) * per_page
    users_status = await db.get_broadcast_users_status(broadcast_id, limit=per_page, offset=offset)
    
    total_pages = (total_users + per_page - 1) // per_page if total_users > 0 else 1
    
    return templates.TemplateResponse("broadcast_detail.html", {
        "request": request,
        "broadcast": dict(broadcast),
        "stats": stats,
        "users_status": users_status,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "total_users": total_users
    })


@app.post("/broadcasts/delete/{broadcast_id}")
async def delete_broadcast(broadcast_id: int):
    """Удалить рассылку"""
    success = await db.delete_broadcast(broadcast_id)
    if not success:
        raise HTTPException(status_code=404, detail="Рассылка не найдена")
    return RedirectResponse(url="/broadcasts", status_code=303)


# Роуты для управления розыгрышами
@app.get("/giveaways", response_class=HTMLResponse)
async def giveaways_page(request: Request):
    """Страница управления розыгрышами"""
    giveaways = await db.get_all_giveaways()
    channels = await db.get_required_channels(active_only=False)
    
    return templates.TemplateResponse("giveaways.html", {
        "request": request,
        "giveaways": giveaways,
        "channels": channels
    })


@app.get("/giveaways/add", response_class=HTMLResponse)
async def add_giveaway_page(request: Request):
    """Страница создания нового розыгрыша"""
    channels = await db.get_required_channels(active_only=False)
    return templates.TemplateResponse("giveaway_form.html", {
        "request": request,
        "giveaway": None,
        "channels": channels
    })


@app.get("/giveaways/edit/{giveaway_id}", response_class=HTMLResponse)
async def edit_giveaway_page(request: Request, giveaway_id: int):
    """Страница редактирования розыгрыша"""
    giveaway = await db.get_giveaway_by_id(giveaway_id)
    if not giveaway:
        raise HTTPException(status_code=404, detail="Розыгрыш не найден")
    
    channels = await db.get_required_channels(active_only=False)
    participants = await db.get_giveaway_participants(giveaway_id)
    winners = await db.get_giveaway_winners(giveaway_id)
    has_winners = await db.has_winners(giveaway_id)
    
    return templates.TemplateResponse("giveaway_form.html", {
        "request": request,
        "giveaway": dict(giveaway),
        "channels": channels,
        "participants": participants,
        "winners": winners,
        "has_winners": has_winners
    })


@app.post("/giveaways/create")
async def create_giveaway(
    title: str = Form(...),
    text: str = Form(...),
    required_channel_id: Optional[str] = Form(None),
    winners_count: int = Form(1)
):
    """Создать новый розыгрыш"""
    giveaway_id = await db.create_giveaway(title, text, required_channel_id, winners_count)
    
    # Отправляем уведомление всем пользователям
    try:
        bot = get_bot_instance()
        if bot:
            users = await db.get_all_users_for_broadcast()
            
            notification_text = (
                f"🎁 <b>Новый розыгрыш!</b>\n\n"
                f"<b>{title}</b>\n\n"
                f"{text}\n\n"
                f"Нажмите кнопку '🎁 Розыгрыши' в меню бота, чтобы принять участие!"
            )
            
            # Отправляем уведомления
            sent_count = 0
            failed_count = 0
            
            for user in users:
                try:
                    await bot.send_message(
                        chat_id=user['user_id'],
                        text=notification_text,
                        parse_mode="HTML"
                    )
                    sent_count += 1
                except Exception as e:
                    logger.warning(f"Не удалось отправить уведомление пользователю {user['user_id']}: {e}")
                    failed_count += 1
            
            logger.info(f"Уведомления о розыгрыше отправлены: {sent_count} успешно, {failed_count} ошибок")
        else:
            logger.warning("Бот не инициализирован, уведомления не отправлены")
    except Exception as e:
        logger.error(f"Ошибка при отправке уведомлений о розыгрыше: {e}", exc_info=True)
        # Не прерываем выполнение, если уведомления не отправились
    
    return RedirectResponse(url="/giveaways", status_code=303)


@app.post("/giveaways/{giveaway_id}/update")
async def update_giveaway(
    giveaway_id: int,
    title: str = Form(...),
    text: str = Form(...),
    required_channel_id: Optional[str] = Form(None),
    winners_count: int = Form(1),
    is_active: bool = Form(False)
):
    """Обновить розыгрыш"""
    success = await db.update_giveaway(
        giveaway_id=giveaway_id,
        title=title,
        text=text,
        required_channel_id=required_channel_id if required_channel_id else None,
        winners_count=winners_count,
        is_active=is_active
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Розыгрыш не найден")
    
    return RedirectResponse(url="/giveaways", status_code=303)


@app.post("/giveaways/{giveaway_id}/delete")
async def delete_giveaway(giveaway_id: int):
    """Удалить розыгрыш"""
    success = await db.delete_giveaway(giveaway_id)
    if not success:
        raise HTTPException(status_code=404, detail="Розыгрыш не найден")
    return RedirectResponse(url="/giveaways", status_code=303)


@app.post("/giveaways/{giveaway_id}/select-winners")
async def select_giveaway_winners(giveaway_id: int):
    """Подвести итоги розыгрыша - выбрать победителей"""
    # Проверяем, существует ли розыгрыш
    giveaway = await db.get_giveaway_by_id(giveaway_id)
    if not giveaway:
        raise HTTPException(status_code=404, detail="Розыгрыш не найден")
    
    # Проверяем, не выбраны ли уже победители
    if await db.has_winners(giveaway_id):
        raise HTTPException(status_code=400, detail="Победители уже выбраны для этого розыгрыша")
    
    # Получаем участников
    participants = await db.get_giveaway_participants(giveaway_id)
    if not participants or len(participants) == 0:
        raise HTTPException(status_code=400, detail="Нет участников для выбора победителей")
    
    # Выбираем победителей
    winners = await db.select_giveaway_winners(giveaway_id)
    
    if not winners:
        raise HTTPException(status_code=500, detail="Ошибка при выборе победителей")
    
    # Отправляем уведомления победителям
    try:
        bot = get_bot_instance()
        if bot:
            winners_text = []
            for i, winner in enumerate(winners, 1):
                winner_name = winner.get('first_name', '') or winner.get('username', '') or f"ID: {winner['user_id']}"
                winners_text.append(f"{i}. {winner_name}")
            
            winners_list = "\n".join(winners_text)
            
            # Отправляем уведомления каждому победителю
            notified_count = 0
            failed_count = 0
            
            for winner in winners:
                try:
                    winner_name = winner.get('first_name', '') or winner.get('username', '') or 'Пользователь'
                    notification_text = (
                        f"🎉 <b>Поздравляем! Вы победили в розыгрыше!</b>\n\n"
                        f"🎁 <b>{giveaway['title']}</b>\n\n"
                        f"{giveaway['text']}\n\n"
                        f"🏆 Вы один из <b>{len(winners)}</b> победителей!\n\n"
                        f"Свяжитесь с администратором для получения приза."
                    )
                    
                    await bot.send_message(
                        chat_id=winner['user_id'],
                        text=notification_text,
                        parse_mode="HTML"
                    )
                    # Отмечаем, что уведомление отправлено
                    await db.mark_winner_notification_sent(giveaway_id, winner['user_id'])
                    notified_count += 1
                except Exception as e:
                    logger.warning(f"Не удалось отправить уведомление победителю {winner['user_id']}: {e}")
                    failed_count += 1
            
            logger.info(f"Уведомления победителям отправлены: {notified_count} успешно, {failed_count} ошибок")
        else:
            logger.warning("Бот не инициализирован, уведомления не отправлены")
    except Exception as e:
        logger.error(f"Ошибка при отправке уведомлений победителям: {e}", exc_info=True)
        # Не прерываем выполнение, если уведомления не отправились
    
    # Деактивируем розыгрыш после выбора победителей
    await db.update_giveaway(giveaway_id=giveaway_id, is_active=False)
    
    return RedirectResponse(url=f"/giveaways/edit/{giveaway_id}", status_code=303)


@app.post("/giveaways/{giveaway_id}/resend-notification/{user_id}")
async def resend_winner_notification(giveaway_id: int, user_id: int):
    """Повторно отправить уведомление победителю"""
    # Проверяем, существует ли розыгрыш
    giveaway = await db.get_giveaway_by_id(giveaway_id)
    if not giveaway:
        raise HTTPException(status_code=404, detail="Розыгрыш не найден")
    
    # Проверяем, является ли пользователь победителем
    winners = await db.get_giveaway_winners(giveaway_id)
    winner = None
    for w in winners:
        if w['user_id'] == user_id:
            winner = w
            break
    
    if not winner:
        raise HTTPException(status_code=404, detail="Пользователь не является победителем этого розыгрыша")
    
    # Отправляем уведомление
    try:
        bot = get_bot_instance()
        if bot:
            winner_name = winner.get('first_name', '') or winner.get('username', '') or 'Пользователь'
            notification_text = (
                f"🎉 <b>Поздравляем! Вы победили в розыгрыше!</b>\n\n"
                f"🎁 <b>{giveaway['title']}</b>\n\n"
                f"{giveaway['text']}\n\n"
                f"🏆 Вы один из <b>{len(winners)}</b> победителей!\n\n"
                f"Свяжитесь с администратором для получения приза."
            )
            
            await bot.send_message(
                chat_id=user_id,
                text=notification_text,
                parse_mode="HTML"
            )
            
            # Отмечаем, что уведомление отправлено
            await db.mark_winner_notification_sent(giveaway_id, user_id)
            
            logger.info(f"Уведомление повторно отправлено победителю {user_id} розыгрыша {giveaway_id}")
        else:
            raise HTTPException(status_code=500, detail="Бот не инициализирован")
    except Exception as e:
        logger.error(f"Ошибка при отправке уведомления победителю {user_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Ошибка при отправке уведомления: {str(e)}")
    
    return RedirectResponse(url=f"/giveaways/edit/{giveaway_id}", status_code=303)


# Роуты для управления обязательными каналами
@app.get("/channels", response_class=HTMLResponse)
async def channels_page(request: Request):
    """Страница управления обязательными каналами"""
    channels = await db.get_required_channels(active_only=False)
    return templates.TemplateResponse("channels.html", {
        "request": request,
        "channels": channels
    })


@app.post("/channels/add")
async def add_channel(
    channel_id: str = Form(...),
    channel_username: Optional[str] = Form(None),
    channel_title: Optional[str] = Form(None),
    display_order: int = Form(0)
):
    """Добавить обязательный канал"""
    await db.add_required_channel(
        channel_id=channel_id,
        channel_username=channel_username,
        channel_title=channel_title,
        display_order=display_order
    )
    return RedirectResponse(url="/channels", status_code=303)


@app.post("/channels/edit/{channel_id}")
async def edit_channel(
    channel_id: int,
    channel_username: Optional[str] = Form(None),
    channel_title: Optional[str] = Form(None),
    display_order: Optional[int] = Form(None),
    is_active: Optional[bool] = Form(None)
):
    """Обновить информацию о канале"""
    # Преобразуем строку в bool для is_active
    is_active_bool = None
    if is_active is not None:
        is_active_bool = bool(is_active)
    
    success = await db.update_required_channel(
        channel_id=channel_id,
        channel_username=channel_username if channel_username else None,
        channel_title=channel_title if channel_title else None,
        display_order=display_order if display_order is not None else None,
        is_active=is_active_bool
    )
    if not success:
        raise HTTPException(status_code=404, detail="Канал не найден")
    return RedirectResponse(url="/channels", status_code=303)


@app.post("/channels/delete/{channel_id}")
async def delete_channel(channel_id: int):
    """Удалить обязательный канал"""
    success = await db.delete_required_channel(channel_id)
    if not success:
        raise HTTPException(status_code=404, detail="Канал не найден")
    return RedirectResponse(url="/channels", status_code=303)


@app.get("/channels/edit/{channel_id}", response_class=HTMLResponse)
async def edit_channel_page(request: Request, channel_id: int):
    """Страница редактирования канала"""
    channel = await db.get_required_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Канал не найден")
    
    return templates.TemplateResponse("edit_channel.html", {
        "request": request,
        "channel": channel
    })


# Роуты для управления кейсами
@app.get("/cases", response_class=HTMLResponse)
async def cases_page(request: Request):
    """Страница управления кейсами"""
    cases = await db.get_all_cases(active_only=False)
    return templates.TemplateResponse("cases.html", {
        "request": request,
        "cases": cases
    })


@app.get("/cases/add", response_class=HTMLResponse)
async def add_case_page(request: Request):
    """Страница добавления кейса"""
    return templates.TemplateResponse("add_case.html", {
        "request": request
    })


@app.post("/cases/add")
async def add_case(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    display_order: int = Form(0),
    is_active: bool = Form(True)
):
    """Добавить кейс"""
    image_path = None
    
    if image_url:
        image_path = image_url
    elif image:
        # Сохраняем изображение
        os.makedirs("uploads/case_images", exist_ok=True)
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join("uploads/case_images", filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"case_images/{filename}"
    
    await db.add_case(
        name=name,
        description=description,
        image_path=image_path,
        display_order=display_order,
        is_active=is_active
    )
    return RedirectResponse(url="/cases", status_code=303)


@app.get("/cases/edit/{case_id}", response_class=HTMLResponse)
async def edit_case_page(request: Request, case_id: int):
    """Страница редактирования кейса"""
    case = await db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Кейс не найден")
    
    prizes = await db.get_case_prizes(case_id, active_only=False)
    
    return templates.TemplateResponse("edit_case.html", {
        "request": request,
        "case": case,
        "prizes": prizes
    })


@app.post("/cases/edit/{case_id}")
async def edit_case(
    case_id: int,
    name: str = Form(...),
    description: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    image_url: Optional[str] = Form(None),
    display_order: Optional[int] = Form(None),
    is_active: Optional[bool] = Form(None)
):
    """Обновить информацию о кейсе"""
    case = await db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Кейс не найден")
    
    image_path = case.get('image_path')
    
    if image_url:
        image_path = image_url
    elif image:
        # Сохраняем новое изображение
        os.makedirs("uploads/case_images", exist_ok=True)
        file_extension = os.path.splitext(image.filename)[1]
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join("uploads/case_images", filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        
        image_path = f"case_images/{filename}"
    
    success = await db.update_case(
        case_id=case_id,
        name=name,
        description=description,
        image_path=image_path,
        display_order=display_order if display_order is not None else None,
        is_active=is_active if is_active is not None else None
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Кейс не найден")
    
    return RedirectResponse(url="/cases", status_code=303)


@app.post("/cases/delete/{case_id}")
async def delete_case(case_id: int):
    """Удалить кейс"""
    success = await db.delete_case(case_id)
    if not success:
        raise HTTPException(status_code=404, detail="Кейс не найден")
    return RedirectResponse(url="/cases", status_code=303)


@app.post("/cases/{case_id}/reset-today")
async def reset_case_today_opens(case_id: int):
    """Сбросить все попытки открытия кейса за сегодня"""
    deleted_count = await db.reset_today_case_opens(case_id=case_id)
    return RedirectResponse(url=f"/cases/{case_id}/statistics", status_code=303)


@app.post("/cases/reset-all-today")
async def reset_all_cases_today_opens():
    """Сбросить все попытки открытия всех кейсов за сегодня"""
    deleted_count = await db.reset_today_case_opens()
    return RedirectResponse(url="/cases", status_code=303)


@app.get("/cases/{case_id}/statistics", response_class=HTMLResponse)
async def case_statistics_page(request: Request, case_id: int):
    """Страница статистики кейса"""
    case = await db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Кейс не найден")
    
    stats_today = await db.get_case_statistics(case_id, days=1)
    stats_week = await db.get_case_statistics(case_id, days=7)
    opens_history = await db.get_case_opens_history(case_id, limit=100)
    
    return templates.TemplateResponse("case_statistics.html", {
        "request": request,
        "case": case,
        "stats_today": stats_today,
        "stats_week": stats_week,
        "opens_history": opens_history
    })


@app.post("/cases/{case_id}/prizes/add")
async def add_case_prize(
    case_id: int,
    prize_name: str = Form(...),
    prize_description: Optional[str] = Form(None),
    donate_amount: int = Form(0),
    drop_chance: float = Form(...),
    display_order: int = Form(0),
    is_active: Optional[str] = Form(None)
):
    """Добавить приз в кейс"""
    # Преобразуем строку в bool для is_active
    is_active_bool = True
    if is_active is not None:
        is_active_bool = is_active.lower() == 'true'
    
    await db.add_case_prize(
        case_id=case_id,
        prize_name=prize_name,
        prize_description=prize_description,
        donate_amount=donate_amount,
        drop_chance=drop_chance,
        display_order=display_order,
        is_active=is_active_bool
    )
    return RedirectResponse(url=f"/cases/edit/{case_id}", status_code=303)


@app.post("/cases/prizes/edit/{prize_id}")
async def edit_case_prize(
    prize_id: int,
    prize_name: str = Form(...),
    prize_description: Optional[str] = Form(None),
    donate_amount: int = Form(0),
    drop_chance: float = Form(...),
    display_order: Optional[int] = Form(None),
    is_active: Optional[str] = Form(None)
):
    """Обновить информацию о призе"""
    prize = await db.get_case_prize(prize_id)
    if not prize:
        raise HTTPException(status_code=404, detail="Приз не найден")
    
    # Преобразуем строку в bool для is_active
    is_active_bool = None
    if is_active is not None:
        is_active_bool = is_active.lower() == 'true'
    
    success = await db.update_case_prize(
        prize_id=prize_id,
        prize_name=prize_name,
        prize_description=prize_description,
        donate_amount=donate_amount,
        drop_chance=drop_chance,
        display_order=display_order,
        is_active=is_active_bool
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Приз не найден")
    
    return RedirectResponse(url=f"/cases/edit/{prize['case_id']}", status_code=303)


@app.post("/cases/prizes/delete/{prize_id}")
async def delete_case_prize(prize_id: int):
    """Удалить приз из кейса"""
    prize = await db.get_case_prize(prize_id)
    if not prize:
        raise HTTPException(status_code=404, detail="Приз не найден")
    
    success = await db.delete_case_prize(prize_id)
    if not success:
        raise HTTPException(status_code=404, detail="Приз не найден")
    
    return RedirectResponse(url=f"/cases/edit/{prize['case_id']}", status_code=303)


# Роуты для управления пользователями
@app.get("/users", response_class=HTMLResponse)
async def users_page(request: Request, search: Optional[str] = None, 
                    min_balance: Optional[int] = None, max_balance: Optional[int] = None,
                    page: int = 1):
    """Страница управления пользователями"""
    limit = 50
    offset = (page - 1) * limit
    
    users = await db.get_all_users(
        search=search,
        min_balance=min_balance,
        max_balance=max_balance,
        limit=limit,
        offset=offset
    )
    
    total_count = await db.get_user_count(
        search=search,
        min_balance=min_balance,
        max_balance=max_balance
    )
    
    total_pages = (total_count + limit - 1) // limit if total_count > 0 else 1
    
    return templates.TemplateResponse("users.html", {
        "request": request,
        "users": users,
        "search": search or "",
        "min_balance": min_balance,
        "max_balance": max_balance,
        "page": page,
        "total_pages": total_pages,
        "total_count": total_count
    })


@app.get("/users/{user_id}", response_class=HTMLResponse)
async def user_profile_page(request: Request, user_id: int):
    """Страница профиля пользователя"""
    user_profile = await db.get_user_profile(user_id)
    if not user_profile:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Получаем список рефералов пользователя
    referrals = await db.get_user_referrals(user_id)
    user_profile['referrals'] = referrals
    
    return templates.TemplateResponse("user_profile.html", {
        "request": request,
        "user": user_profile
    })


@app.post("/users/{user_id}/balance")
async def update_user_balance(user_id: int, amount: int = Form(...), description: Optional[str] = Form(None)):
    """Изменить баланс пользователя"""
    # Проверяем, существует ли пользователь
    user_profile = await db.get_user_profile(user_id)
    if not user_profile:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Изменяем баланс
    success = await db.add_to_user_balance(
        user_id=user_id,
        amount=amount,
        source="admin_panel",
        description=description or f"Изменение баланса администратором: {amount:+d} доната"
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Ошибка при изменении баланса")
    
    # Перенаправляем обратно на страницу профиля
    return RedirectResponse(url=f"/users/{user_id}", status_code=303)


# Роуты для управления заявками на вывод
@app.get("/withdrawals", response_class=HTMLResponse)
async def withdrawals_page(request: Request, status: Optional[str] = None):
    """Страница управления заявками на вывод"""
    requests = await db.get_all_withdrawal_requests(status=status)
    
    # Подсчитываем статистику
    pending_count = len([r for r in requests if r['status'] == 'pending'])
    completed_count = len([r for r in requests if r['status'] == 'completed'])
    total_amount_pending = sum(r['amount'] for r in requests if r['status'] == 'pending')
    
    return templates.TemplateResponse("withdrawals.html", {
        "request": request,
        "requests": requests,
        "status_filter": status,
        "pending_count": pending_count,
        "completed_count": completed_count,
        "total_amount_pending": total_amount_pending
    })


@app.post("/withdrawals/{request_id}/complete")
async def complete_withdrawal(request_id: int, request: Request):
    """Отметить заявку на вывод как выполненную"""
    try:
        # В реальном приложении здесь должна быть проверка авторизации администратора
        # completed_by_user_id = request.session.get('admin_user_id') или что-то подобное
        completed_by_user_id = 1  # Временное значение
        
        # Получаем информацию о заявке до завершения
        withdrawal_request = await db.get_withdrawal_request(request_id)
        if not withdrawal_request:
            raise HTTPException(status_code=404, detail="Заявка не найдена")
        
        # Проверяем, что заявка еще в статусе pending
        if withdrawal_request['status'] != 'pending':
            raise HTTPException(status_code=400, detail=f"Заявка уже обработана (статус: {withdrawal_request['status']})")
        
        # Завершаем заявку
        success = await db.complete_withdrawal_request(request_id, completed_by_user_id)
        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при завершении заявки")
        
        # Отправляем уведомление пользователю через бота
        try:
            bot = get_bot_instance()
            if bot:
                user_id = withdrawal_request['user_id']
                amount = withdrawal_request['amount']
                game_nickname = withdrawal_request['game_nickname']
                server_name = withdrawal_request['server_name']
                
                message_text = (
                    f"✅ <b>Выплата выполнена!</b>\n\n"
                    f"📋 Заявка #{request_id}\n"
                    f"💰 Сумма: <b>{amount} доната</b>\n"
                    f"👤 Ник: <b>{game_nickname}</b>\n"
                    f"🖥️ Сервер: <b>{server_name}</b>\n\n"
                    f"Спасибо, выплата прошла на ваш сервер!"
                )
                
                await bot.send_message(
                    chat_id=user_id,
                    text=message_text,
                    parse_mode="HTML"
                )
                logger.info(f"Уведомление отправлено пользователю {user_id} о выполнении заявки #{request_id}")
            else:
                logger.warning("Бот не инициализирован, уведомление не отправлено")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления пользователю {withdrawal_request.get('user_id', 'unknown')}: {e}", exc_info=True)
            # Не прерываем выполнение, если уведомление не отправилось
        
        return RedirectResponse(url="/withdrawals", status_code=303)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при завершении заявки {request_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {str(e)}")


@app.get("/withdrawals/{request_id}/reject", response_class=HTMLResponse)
async def reject_withdrawal_page(request: Request, request_id: int):
    """Страница отклонения заявки на вывод"""
    withdrawal_request = await db.get_withdrawal_request(request_id)
    if not withdrawal_request:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    
    if withdrawal_request['status'] != 'pending':
        raise HTTPException(status_code=400, detail="Заявка уже обработана")
    
    return templates.TemplateResponse("reject_withdrawal.html", {
        "request": request,
        "withdrawal_request": withdrawal_request
    })


@app.post("/withdrawals/{request_id}/reject")
async def reject_withdrawal(request_id: int, rejection_reason: str = Form(...), request: Request = None):
    """Отклонить заявку на вывод"""
    try:
        rejected_by_user_id = 1  # Временное значение
        
        # Получаем информацию о заявке до отклонения
        withdrawal_request = await db.get_withdrawal_request(request_id)
        if not withdrawal_request:
            raise HTTPException(status_code=404, detail="Заявка не найдена")
        
        if withdrawal_request['status'] != 'pending':
            raise HTTPException(status_code=400, detail="Заявка уже обработана")
        
        # Отклоняем заявку
        success = await db.reject_withdrawal_request(request_id, rejected_by_user_id, rejection_reason)
        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при отклонении заявки")
        
        # Отправляем уведомление пользователю через бота
        try:
            bot = get_bot_instance()
            if bot:
                user_id = withdrawal_request['user_id']
                amount = withdrawal_request['amount']
                game_nickname = withdrawal_request['game_nickname']
                server_name = withdrawal_request['server_name']
                
                message_text = (
                    f"❌ <b>Заявка на вывод отклонена</b>\n\n"
                    f"📋 Заявка #{request_id}\n"
                    f"💰 Сумма: <b>{amount} доната</b>\n"
                    f"👤 Ник: <b>{game_nickname}</b>\n"
                    f"🖥️ Сервер: <b>{server_name}</b>\n\n"
                    f"<b>Причина отклонения:</b>\n{rejection_reason}\n\n"
                    f"⚠️ Баланс остается списанным."
                )
                
                await bot.send_message(
                    chat_id=user_id,
                    text=message_text,
                    parse_mode="HTML"
                )
                logger.info(f"Уведомление отправлено пользователю {user_id} об отклонении заявки #{request_id}")
            else:
                logger.warning("Бот не инициализирован, уведомление не отправлено")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления пользователю {withdrawal_request.get('user_id', 'unknown')}: {e}", exc_info=True)
            # Не прерываем выполнение, если уведомление не отправилось
        
        return RedirectResponse(url="/withdrawals", status_code=303)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при отклонении заявки {request_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {str(e)}")


@app.get("/withdrawals/settings", response_class=HTMLResponse)
async def withdrawal_settings_page(request: Request):
    """Страница настроек вывода доната"""
    settings = await db.get_withdrawal_settings()
    min_amount = settings.get('min_amount', 450)
    
    return templates.TemplateResponse("withdrawal_settings.html", {
        "request": request,
        "min_amount": min_amount
    })


@app.post("/withdrawals/settings")
async def update_withdrawal_settings(
    min_amount: int = Form(...)
):
    """Обновить настройки вывода доната"""
    try:
        if min_amount < 0:
            raise HTTPException(status_code=400, detail="Минимальная сумма не может быть отрицательной")
        
        success = await db.update_withdrawal_settings(min_amount)
        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении настроек")
        
        return RedirectResponse(url="/withdrawals/settings", status_code=303)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении настроек вывода: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {str(e)}")


# Роуты для реферальной системы
@app.get("/referrals", response_class=HTMLResponse)
async def referrals_page(request: Request):
    """Страница статистики рефералов"""
    referrals = await db.get_all_referrals()
    stats = await db.get_referral_statistics()
    top_referrers = await db.get_top_referrers(limit=20)
    
    return templates.TemplateResponse("referrals.html", {
        "request": request,
        "referrals": referrals,
        "total_referrals": stats['total_referrals'],
        "total_rewards": stats['total_rewards'],
        "top_referrers": top_referrers
    })


@app.get("/referrals/settings", response_class=HTMLResponse)
async def referral_settings_page(request: Request):
    """Страница настроек реферальной системы"""
    reward_amount = await db.get_referral_reward_amount()
    
    return templates.TemplateResponse("referral_settings.html", {
        "request": request,
        "reward_amount": reward_amount
    })


@app.post("/referrals/settings")
async def update_referral_settings(
    reward_amount: int = Form(...)
):
    """Обновить настройки реферальной системы"""
    try:
        if reward_amount < 0:
            raise HTTPException(status_code=400, detail="Награда не может быть отрицательной")
        
        success = await db.update_referral_reward_amount(reward_amount)
        if not success:
            raise HTTPException(status_code=500, detail="Ошибка при обновлении настроек")
        
        return RedirectResponse(url="/referrals/settings", status_code=303)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при обновлении настроек реферальной системы: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {str(e)}")


# Роуты для управления промокодами BLACK RUSSIA (старая система)
@app.get("/promocodes", response_class=HTMLResponse)
async def promocodes_page(request: Request):
    """Страница управления промокодами BLACK RUSSIA"""
    promocodes = await db.get_all_promocodes()
    return templates.TemplateResponse("br_promocodes.html", {
        "request": request,
        "promocodes": promocodes
    })


@app.get("/promocodes/add", response_class=HTMLResponse)
async def add_br_promocode_page(request: Request):
    """Страница добавления промокода BLACK RUSSIA"""
    return templates.TemplateResponse("add_br_promocode.html", {
        "request": request
    })


@app.post("/promocodes/add")
async def add_br_promocode(
    code: str = Form(...),
    description: str = Form(""),
    reward: str = Form(""),
    is_active: Optional[str] = Form(None)
):
    """Добавить промокод BLACK RUSSIA"""
    await db.add_promocode(
        code=code.strip(),
        description=description.strip(),
        reward=reward.strip(),
        is_active=(is_active == "1")
    )
    return RedirectResponse(url="/promocodes", status_code=303)


@app.get("/promocodes/edit/{promocode_id}", response_class=HTMLResponse)
async def edit_br_promocode_page(request: Request, promocode_id: int):
    """Страница редактирования промокода BLACK RUSSIA"""
    promocode = await db.get_promocode_by_id(promocode_id)
    if not promocode:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    
    return templates.TemplateResponse("edit_br_promocode.html", {
        "request": request,
        "promocode": promocode
    })


@app.post("/promocodes/edit/{promocode_id}")
async def edit_br_promocode(
    promocode_id: int,
    code: str = Form(...),
    description: str = Form(""),
    reward: str = Form(""),
    is_active: Optional[str] = Form(None)
):
    """Обновить промокод BLACK RUSSIA"""
    success = await db.update_promocode(
        promocode_id=promocode_id,
        code=code.strip(),
        description=description.strip(),
        reward=reward.strip(),
        is_active=(is_active == "1")
    )
    if not success:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    
    return RedirectResponse(url="/promocodes", status_code=303)


@app.post("/promocodes/delete/{promocode_id}")
async def delete_br_promocode(promocode_id: int):
    """Удалить промокод BLACK RUSSIA"""
    success = await db.delete_promocode(promocode_id)
    if not success:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    return RedirectResponse(url="/promocodes", status_code=303)


# Роуты для управления промокодами бота (новая система)
@app.get("/bot-promocodes", response_class=HTMLResponse)
async def bot_promocodes_page(request: Request):
    """Страница управления промокодами бота"""
    promocodes = await db.get_all_bot_promocodes(active_only=False)
    return templates.TemplateResponse("bot_promocodes.html", {
        "request": request,
        "promocodes": promocodes
    })


@app.get("/bot-promocodes/add", response_class=HTMLResponse)
async def add_bot_promocode_page(request: Request):
    """Страница добавления промокода бота"""
    cases = await db.get_all_cases(active_only=True)
    return templates.TemplateResponse("add_promocode.html", {
        "request": request,
        "cases": cases
    })


@app.post("/bot-promocodes/add")
async def add_bot_promocode(
    code: str = Form(...),
    reward_type: str = Form(...),
    reward_value: int = Form(...),
    case_id: Optional[str] = Form(None),
    max_uses: int = Form(1),
    is_active: Optional[str] = Form(None)
):
    """Добавить промокод бота"""
    # Преобразуем case_id в int, если он указан
    case_id_int = None
    if case_id and case_id.strip():
        try:
            case_id_int = int(case_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Некорректный ID кейса")
    
    # Валидация
    if reward_type == "case_spins" and not case_id_int:
        raise HTTPException(status_code=400, detail="Для типа 'case_spins' необходимо указать кейс")
    
    promocode_id = await db.add_bot_promocode(
        code=code.strip(),
        reward_type=reward_type,
        reward_value=reward_value,
        case_id=case_id_int if reward_type == "case_spins" else None,
        max_uses=max_uses
    )
    
    # Если промокод неактивен, обновляем его
    if is_active != "true":
        await db.update_bot_promocode(
            promocode_id=promocode_id,
            code=code.strip(),
            reward_type=reward_type,
            reward_value=reward_value,
            case_id=case_id_int if reward_type == "case_spins" else None,
            max_uses=max_uses,
            is_active=False
        )
    
    return RedirectResponse(url="/bot-promocodes", status_code=303)


@app.get("/bot-promocodes/edit/{promocode_id}", response_class=HTMLResponse)
async def edit_bot_promocode_page(request: Request, promocode_id: int):
    """Страница редактирования промокода бота"""
    promocode = await db.get_bot_promocode_by_id(promocode_id)
    if not promocode:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    
    cases = await db.get_all_cases(active_only=True)
    return templates.TemplateResponse("edit_promocode.html", {
        "request": request,
        "promocode": promocode,
        "cases": cases
    })


@app.post("/bot-promocodes/edit/{promocode_id}")
async def edit_bot_promocode(
    promocode_id: int,
    code: str = Form(...),
    reward_type: str = Form(...),
    reward_value: int = Form(...),
    case_id: Optional[str] = Form(None),
    max_uses: int = Form(1),
    is_active: Optional[str] = Form(None)
):
    """Обновить промокод бота"""
    # Преобразуем case_id в int, если он указан
    case_id_int = None
    if case_id and case_id.strip():
        try:
            case_id_int = int(case_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Некорректный ID кейса")
    
    # Валидация
    if reward_type == "case_spins" and not case_id_int:
        raise HTTPException(status_code=400, detail="Для типа 'case_spins' необходимо указать кейс")
    
    success = await db.update_bot_promocode(
        promocode_id=promocode_id,
        code=code.strip(),
        reward_type=reward_type,
        reward_value=reward_value,
        case_id=case_id_int if reward_type == "case_spins" else None,
        max_uses=max_uses,
        is_active=(is_active == "true")
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    
    return RedirectResponse(url="/bot-promocodes", status_code=303)


@app.post("/bot-promocodes/delete/{promocode_id}")
async def delete_bot_promocode(promocode_id: int):
    """Удалить промокод бота"""
    success = await db.delete_bot_promocode(promocode_id)
    if not success:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    return RedirectResponse(url="/bot-promocodes", status_code=303)


@app.get("/bot-promocodes/{promocode_id}/statistics", response_class=HTMLResponse)
async def bot_promocode_statistics_page(request: Request, promocode_id: int):
    """Страница статистики промокода бота"""
    stats = await db.get_bot_promocode_statistics(promocode_id)
    if not stats or 'promocode' not in stats:
        raise HTTPException(status_code=404, detail="Промокод не найден")
    
    return templates.TemplateResponse("promocode_statistics.html", {
        "request": request,
        "promocode": stats['promocode'],
        "usage": stats.get('usage', [])
    })


@app.get("/proxy-image")
async def proxy_image(url: str):
    """Прокси для загрузки изображений с внешних источников (например, Yandex Disk)"""
    try:
        import urllib.parse
        # Декодируем URL если он был закодирован
        decoded_url = urllib.parse.unquote(url)
        
        # Для Yandex Disk пробуем преобразовать ссылку в формат для прямого доступа
        if 'disk.yandex.ru/i/' in decoded_url:
            file_id = decoded_url.split('/i/')[-1].split('?')[0]
            # Пробуем использовать формат для прямого доступа через getfile.dokpub.com
            direct_url = f"https://getfile.dokpub.com/yandex/get/{file_id}"
            decoded_url = direct_url
        elif 'disk.yandex.ru/d/' in decoded_url:
            file_id = decoded_url.split('/d/')[-1].split('?')[0]
            direct_url = f"https://getfile.dokpub.com/yandex/get/{file_id}"
            decoded_url = direct_url
        
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            # Пробуем получить изображение
            response = await client.get(decoded_url)
            if response.status_code == 200:
                # Определяем content-type
                content_type = response.headers.get('content-type', 'image/jpeg')
                return StreamingResponse(
                    iter([response.content]),
                    media_type=content_type
                )
            else:
                logger.warning(f"Не удалось загрузить изображение {decoded_url}: статус {response.status_code}")
                raise HTTPException(status_code=404, detail="Изображение не найдено")
    except httpx.TimeoutException:
        logger.error(f"Таймаут при загрузке изображения {url}")
        raise HTTPException(status_code=504, detail="Таймаут при загрузке изображения")
    except Exception as e:
        logger.error(f"Ошибка при загрузке изображения {url}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Ошибка при загрузке изображения")


# Роуты для работы с базой данных
# Роуты для системы проверки ссылок перед открытием кейса
@app.get("/case-verify/{session_token}", response_class=HTMLResponse)
async def case_verify_page(request: Request, session_token: str):
    """Страница проверки для пользователя (без авторизации)"""
    # Получаем user_id из query параметров
    user_id = request.query_params.get("user_id")
    return templates.TemplateResponse("case_verify.html", {
        "request": request,
        "session_token": session_token,
        "user_id": user_id
    })


@app.post("/api/case-verify/check", response_class=JSONResponse)
async def check_verification(session_token: str = Form(...), user_id: int = Form(...)):
    """API для проверки времени на сайте"""
    try:
        # Проверяем сессию
        verified = await db.verify_session(session_token, user_id)
        if verified:
            return {"success": True, "message": "Проверка пройдена!"}
        else:
            return {"success": False, "message": "Необходимо провести на сайте минимум 10 секунд"}
    except Exception as e:
        logger.error(f"Ошибка при проверке сессии: {e}", exc_info=True)
        return {"success": False, "message": "Ошибка при проверке"}


# Админ-панель для управления ссылками проверки
@app.get("/case-verification", response_class=HTMLResponse)
async def case_verification_page(request: Request):
    """Страница управления системой проверки ссылок"""
    from datetime import datetime, timedelta
    
    settings = await db.get_verification_settings()
    links = await db.get_all_verification_links()
    current_link = await db.get_current_verification_link()
    clicks_stats = await db.get_link_clicks_statistics(days=7)
    
    # Группируем статистику по ссылкам и вычисляем время до удаления
    stats_by_link = {}
    links_with_deletion_time = []
    now = moscow_now()
    # Убираем timezone для вычислений (работаем с naive datetime)
    if now.tzinfo is not None:
        now = now.replace(tzinfo=None)
    
    for stat in clicks_stats:
        link_id = stat['id']
        if link_id not in stats_by_link:
            stats_by_link[link_id] = {
                'url': stat['url'],
                'total_clicks': 0,
                'today_clicks': 0
            }
        stats_by_link[link_id]['total_clicks'] += stat.get('total_clicks', 0) or 0
        if stat.get('date') == now.date().isoformat():
            stats_by_link[link_id]['today_clicks'] = stat.get('total_clicks', 0) or 0
    
    # Вычисляем время до удаления для каждой ссылки
    for link in links:
        link_dict = dict(link)
        if link_dict.get('post_date'):
            try:
                # Парсим дату поста
                if isinstance(link_dict['post_date'], str):
                    post_date_str = link_dict['post_date'].strip()
                    # Пробуем разные форматы (ISO с T, обычный формат, только дата)
                    formats = [
                        '%Y-%m-%dT%H:%M:%S',      # ISO формат с секундами: 2026-01-19T09:34:00
                        '%Y-%m-%dT%H:%M',          # ISO формат без секунд: 2026-01-19T09:34
                        '%Y-%m-%d %H:%M:%S',       # Обычный формат с секундами: 2026-01-19 09:34:00
                        '%Y-%m-%d %H:%M:%S.%f',    # С микросекундами: 2026-01-19 09:34:00.123456
                        '%Y-%m-%d',                # Только дата: 2026-01-19
                    ]
                    post_date = None
                    for fmt in formats:
                        try:
                            post_date = datetime.strptime(post_date_str, fmt)
                            break
                        except ValueError:
                            continue
                    
                    if post_date is None:
                        raise ValueError(f"Не удалось распарсить дату: {post_date_str}")
                else:
                    post_date = link_dict['post_date']
                
                # Убеждаемся, что post_date без timezone (как и now из moscow_now)
                if post_date.tzinfo is not None:
                    post_date = post_date.replace(tzinfo=None)
                
                # Вычисляем время удаления (post_date + 48 часов)
                deletion_time = post_date + timedelta(hours=48)
                
                # Вычисляем оставшееся время (now тоже без timezone)
                time_until_deletion = deletion_time - now
                
                if time_until_deletion.total_seconds() > 0:
                    # Время до удаления еще не прошло
                    hours = int(time_until_deletion.total_seconds() // 3600)
                    minutes = int((time_until_deletion.total_seconds() % 3600) // 60)
                    link_dict['time_until_deletion'] = f"{hours}ч {minutes}м"
                    link_dict['deletion_time'] = deletion_time.strftime('%Y-%m-%d %H:%M:%S')
                    link_dict['is_expired'] = False
                    link_dict['hours_until_deletion'] = hours  # Для определения цвета
                else:
                    # Время удаления уже прошло
                    link_dict['time_until_deletion'] = "Истекло"
                    link_dict['deletion_time'] = deletion_time.strftime('%Y-%m-%d %H:%M:%S')
                    link_dict['is_expired'] = True
                    link_dict['hours_until_deletion'] = 0
            except Exception as e:
                logger.error(f"Ошибка при вычислении времени удаления для ссылки {link_dict.get('id')}: {e}, post_date={link_dict.get('post_date')}")
                link_dict['time_until_deletion'] = None
                link_dict['is_expired'] = False
                link_dict['hours_until_deletion'] = None
        else:
            link_dict['time_until_deletion'] = None
            link_dict['is_expired'] = False
        
        links_with_deletion_time.append(link_dict)
    
    return templates.TemplateResponse("case_verification.html", {
        "request": request,
        "settings": settings,
        "links": links_with_deletion_time,
        "current_link": current_link,
        "stats_by_link": stats_by_link
    })


@app.post("/case-verification/settings", response_class=RedirectResponse)
async def update_verification_settings(
    is_enabled: bool = Form(False),
    rotation_interval_minutes: int = Form(60)
):
    """Обновить настройки системы проверки"""
    await db.update_verification_settings(is_enabled, rotation_interval_minutes)
    return RedirectResponse(url="/case-verification", status_code=303)


@app.get("/case-verification/links/add", response_class=HTMLResponse)
async def add_verification_link_page(request: Request):
    """Страница добавления ссылки"""
    return templates.TemplateResponse("case_verification_link_form.html", {
        "request": request,
        "link": None,
        "action_url": "/case-verification/links/add"
    })


@app.post("/case-verification/links/add", response_class=RedirectResponse)
async def add_verification_link(
    url: str = Form(...),
    display_order: int = Form(0),
    post_date: str = Form(...)
):
    """Добавить новую ссылку"""
    await db.add_verification_link(url, display_order, post_date)
    return RedirectResponse(url="/case-verification", status_code=303)


@app.get("/case-verification/links/{link_id}/edit", response_class=HTMLResponse)
async def edit_verification_link_page(request: Request, link_id: int):
    """Страница редактирования ссылки"""
    link = await db.get_verification_link_by_id(link_id)
    if not link:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    
    return templates.TemplateResponse("case_verification_link_form.html", {
        "request": request,
        "link": link
    })


@app.post("/case-verification/links/{link_id}/update", response_class=RedirectResponse)
async def update_verification_link_route(
    link_id: int,
    request: Request,
    url: Optional[str] = Form(None),
    display_order: Optional[int] = Form(None),
    is_active: Optional[str] = Form(None),
    post_date: Optional[str] = Form(None)
):
    """Обновить ссылку"""
    # Обрабатываем is_active как строку из формы
    is_active_bool = None
    if is_active is not None:
        is_active_bool = is_active == "1" or is_active == "true"
    
    await db.update_verification_link(link_id, url, display_order, is_active_bool, post_date)
    return RedirectResponse(url="/case-verification", status_code=303)


@app.post("/case-verification/links/{link_id}/delete", response_class=RedirectResponse)
async def delete_verification_link_route(link_id: int):
    """Удалить ссылку"""
    await db.delete_verification_link(link_id)
    return RedirectResponse(url="/case-verification", status_code=303)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

