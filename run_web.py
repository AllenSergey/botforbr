import sys
import traceback

try:
    from web_app import app
    import uvicorn
    print("Запуск веб-сервера на http://0.0.0.0:8003")
    uvicorn.run(app, host="0.0.0.0", port=8003, log_level="info")
except Exception as e:
    print(f"Ошибка при запуске: {e}")
    traceback.print_exc()
    sys.exit(1)

