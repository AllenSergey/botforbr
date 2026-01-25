#!/usr/bin/env python3
"""
Скрипт для получения статистики заработка с Рекламной сети Яндекса (РСЯ)

Документация API: https://yandex.ru/dev/partner-statistics/doc/ru/reference/statistics-get2

Для работы необходимо:
1. Получить OAuth-токен в Партнерском интерфейсе:
   - Перейдите на https://partner.yandex.ru/
   - Войдите в аккаунт
   - Перейдите в Настройки → API → Создать токен
   
2. Установить токен в переменную окружения YANDEX_RSA_TOKEN
   или передать его параметром --token

Использование:
    python yandex_rsa_stats.py                      # Статистика за сегодня
    python yandex_rsa_stats.py --channels           # Список каналов со статистикой
    python yandex_rsa_stats.py --channel 17425549   # Статистика по конкретному каналу
    python yandex_rsa_stats.py --from 2025-12-01 --to 2025-12-25
"""

import os
import sys
import argparse
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any

try:
    import requests
except ImportError:
    print("Ошибка: модуль requests не установлен")
    print("Установите его командой: pip install requests")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv не обязателен

# Конфигурация API
API_BASE_URL = "https://partner.yandex.ru/api/statistics2/get"


class YandexRSAStats:
    """Класс для работы с API статистики РСЯ"""
    
    def __init__(self, token: str):
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"OAuth {token}",
            "Accept": "application/json",
        })
    
    def get_statistics(
        self,
        period: str,
        fields: List[str] = None,
        dimension_field: str = None,
        entity_field: str = None,
    ) -> Dict[str, Any]:
        """
        Получить статистику за период
        
        Args:
            period: Период в формате "YYYY-MM-DD,YYYY-MM-DD" или "today"/"yesterday"
            fields: Список полей для отчета
            dimension_field: Группировка данных (например, "date|day")
            entity_field: Группировка по сущностям (например, "page_id,page_caption")
            
        Returns:
            Dict с данными статистики
        """
        if fields is None:
            fields = ["partner_wo_nds", "shows", "clicks"]
        
        params = {
            "lang": "ru",
            "period": period,
            "field": ",".join(fields),
            "pretty": "1",
        }
        
        if dimension_field:
            params["dimension_field"] = dimension_field
        if entity_field:
            params["entity_field"] = entity_field
        
        try:
            response = self.session.get(API_BASE_URL, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("result") == "ok":
                    return data
                else:
                    raise APIError(f"Ошибка API: {json.dumps(data.get('errors', data), ensure_ascii=False)}")
            elif response.status_code == 401:
                raise AuthenticationError("Неверный токен авторизации")
            elif response.status_code == 403:
                raise AuthenticationError("Доступ запрещен")
            else:
                raise APIError(f"Ошибка API: {response.status_code} - {response.text}")
                
        except requests.exceptions.RequestException as e:
            raise APIError(f"Ошибка сети: {e}")
    
    def get_channels(self, date_from: str, date_to: str) -> List[Dict[str, Any]]:
        """Получить список каналов/сайтов со статистикой"""
        period = f"{date_from},{date_to}"
        
        data = self.get_statistics(
            period=period,
            fields=["partner_wo_nds", "ecpm_partner_wo_nds", "shows", "clicks"],
            entity_field="page_id,page_caption",
        )
        
        channels = []
        if "data" in data:
            for point in data["data"].get("points", []):
                dims = point.get("dimensions", {})
                measures = point.get("measures", [{}])[0]
                
                channels.append({
                    "id": dims.get("page_id", "?"),
                    "name": dims.get("page_caption", "-"),
                    "income": measures.get("partner_wo_nds", 0) or 0,
                    "ecpm": measures.get("ecpm_partner_wo_nds", 0) or 0,
                    "shows": measures.get("shows", 0) or 0,
                    "clicks": measures.get("clicks", 0) or 0,
                })
        
        return sorted(channels, key=lambda x: x["income"], reverse=True)
    
    def get_channel_stats(self, channel_id: str, date_from: str, date_to: str) -> Dict[str, Any]:
        """Получить детальную статистику по конкретному каналу"""
        period = f"{date_from},{date_to}"
        
        # Получаем статистику с группировкой по page_id и дням
        data = self.get_statistics(
            period=period,
            fields=["partner_wo_nds", "ecpm_partner_wo_nds", "shows", "clicks"],
            dimension_field="date|day",
            entity_field="page_id,page_caption",
        )
        
        result = {
            "channel_id": channel_id,
            "channel_name": "",
            "period": f"{date_from} - {date_to}",
            "total_income": 0.0,
            "total_shows": 0,
            "total_clicks": 0,
            "avg_ecpm": 0.0,
            "daily_data": [],
        }
        
        if "data" in data:
            for point in data["data"].get("points", []):
                dims = point.get("dimensions", {})
                page_id = str(dims.get("page_id", ""))
                
                if page_id == str(channel_id):
                    measures = point.get("measures", [{}])[0]
                    
                    date_val = dims.get("date", [""])
                    if isinstance(date_val, list):
                        date_val = date_val[0] if date_val else ""
                    
                    if not result["channel_name"]:
                        result["channel_name"] = dims.get("page_caption", "-")
                    
                    income = measures.get("partner_wo_nds", 0) or 0
                    shows = measures.get("shows", 0) or 0
                    clicks = measures.get("clicks", 0) or 0
                    ecpm = measures.get("ecpm_partner_wo_nds", 0) or 0
                    
                    result["total_income"] += income
                    result["total_shows"] += shows
                    result["total_clicks"] += clicks
                    
                    result["daily_data"].append({
                        "date": date_val,
                        "income": income,
                        "shows": shows,
                        "clicks": clicks,
                        "ecpm": ecpm,
                    })
        
        # Рассчитываем средний eCPM
        if result["total_shows"] > 0:
            result["avg_ecpm"] = (result["total_income"] / result["total_shows"]) * 1000
        
        # Сортируем по дате
        result["daily_data"] = sorted(result["daily_data"], key=lambda x: x["date"], reverse=True)
        
        return result
    
    def get_income_summary(self, date_from: str, date_to: str, detailed: bool = False) -> Dict[str, Any]:
        """Получить общую сводку по доходам за период"""
        period = f"{date_from},{date_to}"
        dimension_field = "date|day" if detailed else None
        
        data = self.get_statistics(
            period=period,
            fields=["partner_wo_nds", "shows", "clicks"],
            dimension_field=dimension_field,
        )
        
        result = {
            "period": f"{date_from} - {date_to}",
            "total_income": 0.0,
            "total_shows": 0,
            "total_clicks": 0,
            "avg_ctr": 0.0,
            "daily_data": [],
            "raw_response": data,
        }
        
        if "data" in data:
            for point in data["data"].get("points", []):
                measures = point.get("measures", [{}])
                if measures:
                    measure = measures[0]
                    income = measure.get("partner_wo_nds", 0) or 0
                    shows = measure.get("shows", 0) or 0
                    clicks = measure.get("clicks", 0) or 0
                    
                    daily = {"income": income, "shows": shows, "clicks": clicks}
                    
                    dimensions = point.get("dimensions", {})
                    if "date" in dimensions:
                        date_val = dimensions["date"]
                        if isinstance(date_val, list) and date_val:
                            daily["date"] = date_val[0]
                        else:
                            daily["date"] = str(date_val)
                    
                    result["total_income"] += income
                    result["total_shows"] += shows
                    result["total_clicks"] += clicks
                    
                    if detailed:
                        result["daily_data"].append(daily)
            
            # Берем тоталы из ответа
            totals = data["data"].get("totals", {})
            if totals:
                for currency_id, total_list in totals.items():
                    if total_list and isinstance(total_list, list):
                        total = total_list[0]
                        result["total_income"] = total.get("partner_wo_nds", result["total_income"]) or result["total_income"]
                        result["total_shows"] = total.get("shows", result["total_shows"]) or result["total_shows"]
                        result["total_clicks"] = total.get("clicks", result["total_clicks"]) or result["total_clicks"]
                        break
        
        if result["total_shows"] > 0:
            result["avg_ctr"] = (result["total_clicks"] / result["total_shows"]) * 100
        
        return result


class AuthenticationError(Exception):
    pass


class APIError(Exception):
    pass


def format_number(num: float, decimals: int = 2) -> str:
    """Форматирование числа"""
    if isinstance(num, float):
        return f"{num:,.{decimals}f}".replace(",", " ")
    return f"{num:,}".replace(",", " ")


def print_channels(channels: List[Dict], period: str):
    """Вывод списка каналов"""
    print("\n" + "=" * 80)
    print("📺 СТАТИСТИКА ПО КАНАЛАМ/САЙТАМ")
    print("=" * 80)
    print(f"📅 Период: {period}")
    print("-" * 80)
    print(f"{'ID':>12} | {'Название':<30} | {'Доход':>12} | {'eCPM':>8} | {'Показы':>10}")
    print("-" * 80)
    
    total_income = 0
    for ch in channels:
        name = ch['name'][:28] if len(ch['name']) > 28 else ch['name']
        print(f"{ch['id']:>12} | {name:<30} | {ch['income']:>10.2f} ₽ | {ch['ecpm']:>8.2f} | {ch['shows']:>10,}")
        total_income += ch['income']
    
    print("-" * 80)
    print(f"{'ИТОГО':>12} | {'':<30} | {total_income:>10.2f} ₽")
    print("=" * 80 + "\n")


def print_channel_stats(stats: Dict[str, Any]):
    """Вывод статистики по каналу"""
    print("\n" + "=" * 70)
    print(f"📺 {stats['channel_name']}")
    print(f"   ID: {stats['channel_id']}")
    print("=" * 70)
    print(f"📅 Период: {stats['period']}")
    print("-" * 70)
    print(f"💰 Общий доход:    {format_number(stats['total_income'])} ₽")
    print(f"👁  Показы:         {format_number(stats['total_shows'], 0)}")
    print(f"🖱  Клики:          {format_number(stats['total_clicks'], 0)}")
    print(f"📈 Средний eCPM:   {format_number(stats['avg_ecpm'])} ₽")
    
    if stats['daily_data']:
        print("\n" + "-" * 70)
        print("📆 ПО ДНЯМ:")
        print("-" * 70)
        print(f"{'Дата':<12} | {'Доход':>12} | {'eCPM':>10} | {'Показы':>10} | {'Клики':>8}")
        print("-" * 70)
        
        for day in stats['daily_data']:
            print(f"{day['date']:<12} | {day['income']:>10.2f} ₽ | {day['ecpm']:>10.2f} | {day['shows']:>10,} | {day['clicks']:>8,}")
    
    print("=" * 70 + "\n")


def print_statistics(stats: Dict[str, Any], detailed: bool = False):
    """Вывод общей статистики"""
    print("\n" + "=" * 60)
    print("📊 СТАТИСТИКА РСЯ (все каналы)")
    print("=" * 60)
    print(f"📅 Период: {stats['period']}")
    print("-" * 60)
    
    print(f"💰 Доход (без НДС):  {format_number(stats['total_income'])} ₽")
    print(f"👁  Всего показов:   {format_number(stats['total_shows'], 0)}")
    print(f"🖱  Всего кликов:    {format_number(stats['total_clicks'], 0)}")
    print(f"📈 CTR:              {format_number(stats['avg_ctr'])}%")
    
    if stats['total_shows'] > 0:
        cpm = (stats['total_income'] / stats['total_shows']) * 1000
        print(f"💵 CPM (за 1000):    {format_number(cpm)} ₽")
    
    if detailed and stats['daily_data']:
        print("\n" + "-" * 60)
        print("📆 ПО ДНЯМ:")
        print("-" * 60)
        print(f"{'Дата':<12} | {'Показы':>10} | {'Клики':>8} | {'CTR':>7} | {'Доход':>12}")
        print("-" * 60)
        
        for day in sorted(stats['daily_data'], key=lambda x: x.get('date', ''), reverse=True):
            date = day.get('date', '-')
            shows = int(day.get('shows', 0))
            clicks = int(day.get('clicks', 0))
            ctr = (clicks / shows * 100) if shows > 0 else 0
            income = day.get('income', 0)
            print(f"{date:<12} | {shows:>10,} | {clicks:>8,} | {ctr:>6.2f}% | {income:>10.2f} ₽")
    
    print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Статистика РСЯ (Рекламная сеть Яндекса)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  %(prog)s                              # Общая статистика за сегодня
  %(prog)s --channels                   # Список всех каналов/сайтов
  %(prog)s --channel 17425549           # Статистика по каналу
  %(prog)s --from 2025-12-01 --to 2025-12-25 --detailed
        """
    )
    
    parser.add_argument("--token", "-t", help="OAuth-токен")
    parser.add_argument("--from", "-f", dest="date_from", help="Начальная дата (YYYY-MM-DD)")
    parser.add_argument("--to", "-T", dest="date_to", help="Конечная дата (YYYY-MM-DD)")
    parser.add_argument("--yesterday", "-y", action="store_true", help="Статистика за вчера")
    parser.add_argument("--channels", "-c", action="store_true", help="Показать список каналов/сайтов")
    parser.add_argument("--channel", "-C", dest="channel_id", help="ID канала для детальной статистики")
    parser.add_argument("--detailed", "-D", action="store_true", help="Детализация по дням")
    parser.add_argument("--json", "-j", action="store_true", help="JSON вывод")
    parser.add_argument("--raw", action="store_true", help="Сырой ответ API")
    
    args = parser.parse_args()
    
    token = args.token or os.environ.get("YANDEX_RSA_TOKEN")
    
    if not token:
        print("❌ Токен не указан!")
        print("Укажите: --token YOUR_TOKEN или YANDEX_RSA_TOKEN в .env")
        print("Получить: https://partner.yandex.ru/ → Настройки → API")
        sys.exit(1)
    
    # Определяем период
    if args.date_from and args.date_to:
        date_from, date_to = args.date_from, args.date_to
    elif args.yesterday:
        yesterday = datetime.now() - timedelta(days=1)
        date_from = date_to = yesterday.strftime("%Y-%m-%d")
    else:
        date_from = date_to = datetime.now().strftime("%Y-%m-%d")
    
    try:
        datetime.strptime(date_from, "%Y-%m-%d")
        datetime.strptime(date_to, "%Y-%m-%d")
    except ValueError:
        print("❌ Неверный формат даты. Используйте YYYY-MM-DD")
        sys.exit(1)
    
    try:
        api = YandexRSAStats(token)
        
        if args.channels:
            # Список каналов
            print(f"🔄 Загружаю список каналов за {date_from} - {date_to}...")
            channels = api.get_channels(date_from, date_to)
            
            if args.json:
                print(json.dumps(channels, indent=2, ensure_ascii=False))
            else:
                print_channels(channels, f"{date_from} - {date_to}")
                
        elif args.channel_id:
            # Статистика по конкретному каналу
            print(f"🔄 Загружаю статистику канала {args.channel_id}...")
            stats = api.get_channel_stats(args.channel_id, date_from, date_to)
            
            if args.json:
                print(json.dumps(stats, indent=2, ensure_ascii=False))
            else:
                print_channel_stats(stats)
                
        else:
            # Общая статистика
            print(f"🔄 Загружаю статистику за {date_from} - {date_to}...")
            stats = api.get_income_summary(date_from, date_to, detailed=args.detailed)
            
            if args.json:
                output = {
                    "period": stats["period"],
                    "total_income": stats["total_income"],
                    "total_shows": stats["total_shows"],
                    "total_clicks": stats["total_clicks"],
                    "avg_ctr": stats["avg_ctr"],
                }
                if args.detailed:
                    output["daily_data"] = stats["daily_data"]
                print(json.dumps(output, indent=2, ensure_ascii=False))
            elif args.raw:
                print(json.dumps(stats["raw_response"], indent=2, ensure_ascii=False))
            else:
                print_statistics(stats, detailed=args.detailed)
                
    except AuthenticationError as e:
        print(f"❌ Ошибка авторизации: {e}")
        sys.exit(1)
    except APIError as e:
        print(f"❌ Ошибка API: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
