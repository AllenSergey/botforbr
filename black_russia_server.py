"""
Модуль для получения онлайна серверов Black Russia
На основе найденной структуры JSON данных
"""
import aiohttp
import asyncio
import json
import logging
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)


class BlackRussiaServer:
    """Класс для работы с серверами Black Russia"""
    
    def __init__(self):
        self.base_url = "https://blackrussia.online"
    
    async def get_servers_data(self) -> Optional[List[Dict]]:
        """
        Получить данные всех серверов
        
        Returns:
            List[Dict] с информацией о серверах или None
        """
        async with aiohttp.ClientSession() as session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
                'Referer': 'https://blackrussia.online/',
                'Origin': 'https://blackrussia.online'
            }
            
            try:
                url = f"{self.base_url}/api/gameservers"
                # Увеличиваем таймаут до 15 секунд для надежности
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15, connect=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Проверяем структуру данных
                        if isinstance(data, list) and len(data) > 0:
                            if isinstance(data[0], dict) and 'id' in data[0] and 'online' in data[0]:
                                logger.info(f"Успешно получено {len(data)} серверов через API")
                                return data
                        
                        # Если это объект с массивом серверов
                        if isinstance(data, dict):
                            for key in ['servers', 'gameservers', 'data', 'items', 'list']:
                                if key in data and isinstance(data[key], list):
                                    if len(data[key]) > 0 and isinstance(data[key][0], dict):
                                        if 'id' in data[key][0] and 'online' in data[key][0]:
                                            logger.info(f"Успешно получено {len(data[key])} серверов через API (ключ: {key})")
                                            return data[key]
                        logger.warning(f"API вернул неожиданный формат данных: {type(data)}")
                    else:
                        logger.warning(f"API вернул статус {response.status} вместо 200")
            except asyncio.TimeoutError:
                logger.error(f"Таймаут подключения к {self.base_url}/api/gameservers")
            except aiohttp.ClientError as e:
                logger.error(f"Ошибка подключения к API: {e}")
            except Exception as e:
                logger.error(f"Ошибка при получении данных серверов: {e}", exc_info=True)
            
            return None
    
    async def get_server_online(self, server_id: int = 43) -> Optional[Dict]:
        """
        Получить онлайн конкретного сервера
        
        Args:
            server_id: ID сервера (43 для VLADIVOSTOK)
        
        Returns:
            Dict с информацией о сервере или None
        """
        servers = await self.get_servers_data()
        if servers:
            for server in servers:
                if server.get('id') == server_id:
                    return {
                        'id': server.get('id'),
                        'name': server.get('name', 'N/A'),
                        'online': server.get('online', 0),
                        'max_online': server.get('max_online', 0),
                        'sym_id': server.get('sym_id', ''),
                        'color': server.get('color', ''),
                        'x2': server.get('x2', False)
                    }
        return None
    
    async def get_all_servers_online(self) -> Optional[List[Dict]]:
        """Получить онлайн всех серверов"""
        servers = await self.get_servers_data()
        if servers:
            return [
                {
                    'id': s.get('id'),
                    'name': s.get('name', 'N/A'),
                    'online': s.get('online', 0),
                    'max_online': s.get('max_online', 0),
                    'sym_id': s.get('sym_id', ''),
                    'color': s.get('color', ''),
                    'x2': s.get('x2', False)
                }
                for s in servers
            ]
        return None


async def test_api():
    """Тестирование API"""
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ API BLACK RUSSIA")
    print("=" * 60)
    
    server = BlackRussiaServer()
    
    print("\n1. Получение данных всех серверов...")
    servers = await server.get_servers_data()
    
    if servers:
        print(f"   OK! Получено серверов: {len(servers)}")
        print(f"\n   Первые 3 сервера:")
        for s in servers[:3]:
            print(f"     - ID: {s.get('id')}, Название: {s.get('name')}, Онлайн: {s.get('online')}/{s.get('max_online')}")
        
        print("\n2. Поиск сервера VLADIVOSTOK (ID: 43)...")
        vladivostok = await server.get_server_online(43)
        if vladivostok:
            print(f"   OK! Найден сервер:")
            print(f"     ID: {vladivostok['id']}")
            print(f"     Название: {vladivostok['name']}")
            print(f"     Онлайн: {vladivostok['online']}/{vladivostok['max_online']}")
            print(f"     Sym ID: {vladivostok.get('sym_id', 'N/A')}")
        else:
            print("   Сервер с ID 43 не найден")
            print("   Проверяем все серверы...")
            for s in servers:
                if 'vladivostok' in str(s.get('name', '')).lower() or s.get('id') == 43:
                    print(f"     Найден: {s}")
    else:
        print("   FAIL - не удалось получить данные")
        print("\n   Возможные причины:")
        print("   - Endpoint не найден")
        print("   - Требуется авторизация")
        print("   - Защита от ботов")
        print("\n   Попробуйте найти правильный endpoint через DevTools браузера")


if __name__ == "__main__":
    import json
    try:
        asyncio.run(test_api())
    except ImportError:
        print("Установите: pip install aiohttp")
    except Exception as e:
        print(f"Ошибка: {e}")
