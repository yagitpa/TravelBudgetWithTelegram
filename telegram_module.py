import json
import os
from datetime import datetime
from typing import Dict, List, Optional

class TelegramPostManager:
    def __init__(self):
        # First try config.py, then environment variables
        self.bot_token = ""
        self.channel_id = ""
        
        # Try config.py first
        try:
            import config
            self.bot_token = getattr(config, 'TELEGRAM_BOT_TOKEN', "")
            self.channel_id = getattr(config, 'TELEGRAM_CHANNEL_ID', "")
        except ImportError:
            pass
        
        # Fall back to environment variables if not set
        if not self.bot_token:
            self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not self.channel_id:
            self.channel_id = os.getenv("TELEGRAM_CHANNEL_ID", "")
        
        print(f"DEBUG: token set: {bool(self.bot_token)}, channel set: {bool(self.channel_id)}")
        
        self.data_dir = "data"
        self.favorites_file = os.path.join(self.data_dir, "favorites.json")
        self.scheduled_file = os.path.join(self.data_dir, "scheduled.json")
        
        os.makedirs(self.data_dir, exist_ok=True)
        for file in [self.favorites_file, self.scheduled_file]:
            if not os.path.exists(file):
                with open(file, 'w', encoding='utf-8') as f:
                    json.dump([], f)
    
    def generate_post_content(self, budget_data: Dict, form_data: Dict, excursions: List[str]) -> str:
        direction = form_data.get('direction', 'Unknown')
        city = form_data.get('city', 'Unknown')
        season = form_data.get('season', '')
        people = form_data.get('people', 1)
        hotel_stars = form_data.get('hotel_stars', '')
        days = form_data.get('days', 1)
        
        season_map = {
            "high": "высокий сезон (июнь–сентябрь)",
            "low": "низкий сезон (ноябрь–март)",
            "mid": "межсезонье (апрель, май, октябрь)",
            "newyear": "новогодние праздники"
        }
        season_text = season_map.get(season, season)
        
        total = budget_data.get('total', 0)
        flights = budget_data.get('flights_or_train', 0)
        hotel = budget_data.get('hotel', 0)
        excursions_cost = budget_data.get('excursions', 0)
        food = budget_data.get('food', 0)
        transport = budget_data.get('local_transport', 0)
        insurance = budget_data.get('insurance', 0)
        contingency = budget_data.get('contingency', 0)
        
        # Markdown format for Telegram
        post = f"✈️ *Путеводитель: {direction} из {city}*\n\n"
        post += f"🗓 Планируете поездку в {season_text}? Отличный выбор! {people} {'путешественник' if people == 1 else 'путешественников'} ждёт незабываемое приключение на {days} {'день' if days == 1 else 'дней'} в {direction}.\n\n"
        
        post += f"🏨 *Где остановиться:* {hotel_stars} отель — комфортный выбор для вашего отдыха. За {days} {'день' if days == 1 else 'дней'} проживание обойдётся в {hotel:,.0f} руб.\n\n"
        
        if excursions and excursions_cost > 0:
            post += f"🎭 *Что обязательно посмотреть:*\n"
            for exc in excursions:
                post += f"  • {exc}\n"
            post += f"\n💎 Общая стоимость экскурсий: {excursions_cost:,.0f} руб.\n\n"
        
        post += f"🍝 *Питание и транспорт:*\n"
        post += f"  • Вкусные обеды и ужины: ~{food:,.0f} руб. за всю поездку\n"
        post += f"  • Метро, автобусы, такси: ~{transport:,.0f} руб.\n\n"
        
        post += f"💰 *Итого бюджет:* {total:,.0f} руб. ({total/100:,.0f} €)\n"
        post += f"  • Перелёт/поезд: {flights:,.0f} руб.\n"
        post += f"  • Проживание: {hotel:,.0f} руб.\n"
        post += f"  • Страховка (на всех): {insurance:,.0f} руб.\n"
        post += f"  • Запас на сувениры и мелкие расходы: {contingency:,.0f} руб.\n\n"
        
        post += f"💡 *Советы от местных:*\n"
        post += f"• Бронируйте отель заранее — в {season_text} цены растут!\n"
        post += f"• Купите городской проездной для экономии на транспорте.\n"
        post += f"• Не забудьте страховку — спокойствие стоит того.\n"
        post += f"• Местные рынки часто вкуснее и дешевле туристических ловушек.\n\n"
        
        post += f"🌟 Желаем ярких впечатлений в {direction}! Не забудьте зарядить камеру! 📸"
        
        return post
    
    def publish_post(self, post_content: str) -> Dict:
        """Publish post to Telegram channel"""
        import urllib.request
        import urllib.parse
        import json as json_mod
        
        print(f"DEBUG publish_post: token={'set' if self.bot_token else 'NOT SET'}, channel={'set' if self.channel_id else 'NOT SET'}")
        print(f"DEBUG publish_post: channel_id={repr(self.channel_id)}, content_length={len(post_content)}")
        
        if not self.bot_token or not self.channel_id:
            return {"success": False, "error": "Bot token or channel ID not configured"}
        
        # Use POST with data like successful test
        data_dict = {
            "chat_id": self.channel_id,
            "text": post_content,
            "parse_mode": "Markdown"
        }
        post_data = urllib.parse.urlencode(data_dict).encode('utf-8')
        
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        print(f"DEBUG: Sending POST to Telegram API: {url[:100]}...")
        print(f"DEBUG: POST data dict: {data_dict}")
        print(f"DEBUG: POST data encoded: {post_data[:200]}")
        
        try:
            request = urllib.request.Request(url, data=post_data, headers={'Content-Type': 'application/x-www-form-urlencoded'})
            response = urllib.request.urlopen(request, timeout=10)
            result = json_mod.loads(response.read().decode('utf-8'))
            print(f"DEBUG Telegram API response: {result}")
            if result.get("ok"):
                return {"success": True, "message_id": result["result"]["message_id"]}
            else:
                return {"success": False, "error": result.get("description", f"Unknown error: {result}")}
        except urllib.error.HTTPError as e:
            error_content = e.read().decode('utf-8')
            print(f"DEBUG HTTP Error: {e.code}, content: {error_content[:200]}")
            return {"success": False, "error": f"HTTP {e.code}: {error_content}"}
        except Exception as e:
            print(f"DEBUG Exception: {e}")
            return {"success": False, "error": str(e)}
    
    def save_to_favorites(self, post_content: str, metadata: Dict) -> bool:
        try:
            with open(self.favorites_file, 'r', encoding='utf-8') as f:
                favorites = json.load(f)
            
            post_entry = {
                "id": len(favorites) + 1,
                "content": post_content,
                "metadata": metadata,
                "created_at": datetime.now().isoformat()
            }
            favorites.append(post_entry)
            
            with open(self.favorites_file, 'w', encoding='utf-8') as f:
                json.dump(favorites, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception:
            return False
    
    def get_favorites(self) -> List[Dict]:
        try:
            with open(self.favorites_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    
    def delete_favorite(self, post_id: int) -> bool:
        try:
            with open(self.favorites_file, 'r', encoding='utf-8') as f:
                favorites = json.load(f)
            
            favorites = [p for p in favorites if p.get("id") != post_id]
            
            with open(self.favorites_file, 'w', encoding='utf-8') as f:
                json.dump(favorites, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception:
            return False
    
    def schedule_post(self, post_content: str, publish_at: str, metadata: Dict) -> bool:
        try:
            with open(self.scheduled_file, 'r', encoding='utf-8') as f:
                scheduled = json.load(f)
            
            post_entry = {
                "id": len(scheduled) + 1,
                "content": post_content,
                "metadata": metadata,
                "publish_at": publish_at,
                "created_at": datetime.now().isoformat(),
                "status": "scheduled"
            }
            scheduled.append(post_entry)
            
            with open(self.scheduled_file, 'w', encoding='utf-8') as f:
                json.dump(scheduled, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception:
            return False
    
    def get_scheduled(self) -> List[Dict]:
        try:
            with open(self.scheduled_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    
    def delete_scheduled(self, post_id: int) -> bool:
        try:
            with open(self.scheduled_file, 'r', encoding='utf-8') as f:
                scheduled = json.load(f)
            
            scheduled = [p for p in scheduled if p.get("id") != post_id]
            
            with open(self.scheduled_file, 'w', encoding='utf-8') as f:
                json.dump(scheduled, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception:
            return False
