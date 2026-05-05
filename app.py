from flask import Flask, render_template, request, jsonify
import json
import os
from openai import OpenAI
from telegram_module import TelegramPostManager

app = Flask(__name__)

EUR_TO_RUB = 100.0

try:
    from config import PROXYAPI_KEY, PROXYAPI_BASE_URL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID
except ImportError:
    PROXYAPI_KEY = os.getenv("PROXYAPI_KEY", "")
    PROXYAPI_BASE_URL = os.getenv("PROXYAPI_BASE_URL", "https://api.proxyapi.ru/openai/v1")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")

client = OpenAI(
    api_key=PROXYAPI_KEY,
    base_url=PROXYAPI_BASE_URL
)

tg_manager = TelegramPostManager()
if not tg_manager.bot_token or not tg_manager.channel_id:
    if TELEGRAM_BOT_TOKEN:
        tg_manager.bot_token = TELEGRAM_BOT_TOKEN
    if TELEGRAM_CHANNEL_ID:
        tg_manager.channel_id = TELEGRAM_CHANNEL_ID

EXCURSIONS = {
    "Париж": ["Эйфелева башня", "Лувр", "Монмартр", "Круиз по Сене", "Версаль", "Диснейленд"],
    "Рим": ["Колизей и Римский форум", "Ватикан и Сикстинская капелла", "Фонтан ди Треви", "Пантеон", "Замок Святого Ангела"],
    "Барселона": ["Саграда Фамилия", "Парк Гуэль", "Готический квартал", "Музей Пикассо", "Аквариум Барселоны"],
    "Амстердам": ["Музей Ван Гога", "Круиз по каналам", "Квартал красных фонарей", "Рейксмюсеум", "Цветочный рынок"],
    "Прага": ["Пражский град", "Карлов мост", "Староместская площадь", "Золотая улочка", "Круиз по Влтаве"],
    "Вена": ["Шёнбрунн", "Хофбург", "Бельведер", "Кафе Захер", "Венская опера"],
    "Берлин": ["Бранденбургские ворота", "Берлинская стена", "Музей Пергамон", "Рейхстаг", "Остров музеев"],
    "Лиссабон": ["Баирру-Алту", "Трамвай 28", "Жеронимуш", "Замок Святого Георгия", "Белен"],
    "Дубровник": ["Стены Дубровника", "Кафедральный собор", "Лодка на остров Локрум", "Городские ворота", "Канатная дорога"],
    "Будапешт": ["Парламент", "Рыбацкая крепость", "Термальные купальни Сечени", "Пештская сторона", "Рынок Халл"]
}

SEASONS = [
    ("high", "Высокий сезон (июнь–сентябрь)"),
    ("low", "Низкий сезон (ноябрь–март)"),
    ("mid", "Межсезонье (апрель, май, октябрь)"),
    ("newyear", "Новогодние праздники")
]

TRANSPORT = ["Самолёт", "Поезд"]
HOTEL_STARS = ["3★", "4★", "5★"]

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html",
                           directions=list(EXCURSIONS.keys()),
                           seasons=SEASONS,
                           transport=TRANSPORT,
                           hotel_stars=HOTEL_STARS,
                           excursions_json=json.dumps(EXCURSIONS),
                           selected_excursions=[],
                           form_data={})

@app.route("/calculate", methods=["POST"])
def calculate():
    try:
        city = request.form.get("city", "")
        season = request.form.get("season", "")
        direction = request.form.get("direction", "")
        transport = request.form.get("transport", "")
        people = int(request.form.get("people", 1))
        hotel_stars = request.form.get("hotel_stars", "")
        days = int(request.form.get("days", 1))
        contingency_percent = int(request.form.get("contingency_percent", 20))
        selected_excursions = request.form.getlist("excursions")

        season_map = {
            "high": "высокий сезон (июнь–сентябрь)",
            "low": "низкий сезон (ноябрь–март)",
            "mid": "межсезонье (апрель, май, октябрь)",
            "newyear": "новогодние праздники"
        }
        season_text = season_map.get(season, season)

        prompt = f"""Ты — эксперт по туризму. Рассчитай бюджет семейного путешествия по параметрам:
- Город отправления: {city}
- Направление: {direction}
- Сезон: {season_text}
- Способ перемещения: {transport}
- Количество человек: {people}
- Категория отеля: {hotel_stars}
- Количество дней: {days}
- Выбранные экскурсии: {', '.join(selected_excursions) if selected_excursions else 'нет'}
- Процент на непредвиденные расходы: {contingency_percent}%

Верни ТОЛЬКО JSON-объект в формате:
{{
  "flights_or_train": число,
  "hotel": число,
  "excursions": число (общая стоимость ВЫБРАННЫХ экскурсий для всех людей в рублях),
  "food": число,
  "local_transport": число,
  "insurance": число,
  "contingency": число,
  "total": число,
  "notes": "пояснения на русском языке"
}}
Все суммы в рублях. Для экскурсий укажи сумму исходя из выбранных {len(selected_excursions)} экскурсий."""

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Ты помощник по планированию путешествий. Отвечай строго в JSON. Никаких изображений."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000,
            stream=False
        )

        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()

        budget_data = json.loads(content)

        required_fields = ["flights_or_train", "hotel", "excursions", "food",
                           "local_transport", "insurance", "contingency", "total", "notes"]
        for field in required_fields:
            if field not in budget_data:
                raise ValueError(f"Отсутствует поле {field} в ответе AI")

        total = budget_data.get("total", 0)
        if total > 0:
            chart_labels = ["Перелёт/поезд", "Отель", "Экскурсии", "Питание", "Транспорт", "Страховка", "Резерв"]
            chart_values = [
                budget_data.get("flights_or_train", 0),
                budget_data.get("hotel", 0),
                budget_data.get("excursions", 0),
                budget_data.get("food", 0),
                budget_data.get("local_transport", 0),
                budget_data.get("insurance", 0),
                budget_data.get("contingency", 0)
            ]
            chart_data = {"labels": chart_labels, "values": chart_values}
        else:
            chart_data = {"labels": [], "values": []}

        summary_lines = [
            f"Бюджет путешествия: {direction} ({season_text})",
            f"Пассажиры: {people} чел., {days} дней, отель {hotel_stars}",
            f"Перелёт/поезд: {budget_data['flights_or_train']:,.0f} руб.",
            f"Отель: {budget_data['hotel']:,.0f} руб.",
            f"Экскурсии: {budget_data['excursions']:,.0f} руб.",
            f"Питание: {budget_data['food']:,.0f} руб.",
            f"Местный транспорт: {budget_data['local_transport']:,.0f} руб.",
            f"Страховка: {budget_data['insurance']:,.0f} руб.",
            f"Непредвиденные расходы: {budget_data['contingency']:,.0f} руб.",
            f"ИТОГО: {budget_data['total']:,.0f} руб.",
            f"Примечания: {budget_data['notes']}"
        ]
        summary_text = "\n".join(summary_lines)

        # Конвертация в евро
        eur_rub_rate = 100.0
        budget_eur = {
            "flights_or_train": budget_data.get("flights_or_train", 0) / eur_rub_rate,
            "hotel": budget_data.get("hotel", 0) / eur_rub_rate,
            "excursions": budget_data.get("excursions", 0) / eur_rub_rate,
            "food": budget_data.get("food", 0) / eur_rub_rate,
            "local_transport": budget_data.get("local_transport", 0) / eur_rub_rate,
            "insurance": budget_data.get("insurance", 0) / eur_rub_rate,
            "contingency": budget_data.get("contingency", 0) / eur_rub_rate,
            "total": budget_data.get("total", 0) / eur_rub_rate
        }

        # Generate Telegram post content
        telegram_post = tg_manager.generate_post_content(budget_data, request.form, selected_excursions)
        
        return render_template("index.html",
                               directions=list(EXCURSIONS.keys()),
                               seasons=SEASONS,
                               transport=TRANSPORT,
                               hotel_stars=HOTEL_STARS,
                               excursions_json=json.dumps(EXCURSIONS),
                               budget=budget_data,
                               budget_eur=budget_eur,
                               chart_data=chart_data,
                               summary_text=summary_text,
                               form_data=request.form,
                               selected_excursions=selected_excursions,
                               telegram_post=telegram_post)

    except json.JSONDecodeError as e:
        error_msg = f"Ошибка разбора ответа AI: {str(e)}"
        return render_template("index.html",
                               directions=list(EXCURSIONS.keys()),
                               seasons=SEASONS,
                               transport=TRANSPORT,
                               hotel_stars=HOTEL_STARS,
                               excursions_json=json.dumps(EXCURSIONS),
                               error=error_msg,
                               selected_excursions=[])
    except Exception as e:
        error_msg = f"Произошла ошибка: {str(e)}"
        return render_template("index.html",
                               directions=list(EXCURSIONS.keys()),
                               seasons=SEASONS,
                               transport=TRANSPORT,
                               hotel_stars=HOTEL_STARS,
                               excursions_json=json.dumps(EXCURSIONS),
                               error=error_msg,
                                selected_excursions=[])

@app.route("/generate_post", methods=["POST"])
def generate_post():
    try:
        budget_data = json.loads(request.form.get("budget_data", "{}"))
        form_data = json.loads(request.form.get("form_data", "{}"))
        selected_excursions = json.loads(request.form.get("selected_excursions", "[]"))
        
        post_content = tg_manager.generate_post_content(budget_data, form_data, selected_excursions)
        return jsonify({"success": True, "post": post_content})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/publish_post", methods=["POST"])
def publish_post():
    try:
        post_content = request.form.get("post_content", "")
        print(f"DEBUG: Publishing post, length={len(post_content)}")
        if not post_content:
            return jsonify({"success": False, "error": "Post content is empty"})
        
        result = tg_manager.publish_post(post_content)
        print(f"DEBUG: Publish result: {result}")
        # Ensure result is a dict with JSON-serializable values
        if isinstance(result, dict):
            return jsonify(result)
        else:
            return jsonify({"success": False, "error": f"Invalid result type: {type(result)}"})
    except Exception as e:
        print(f"DEBUG: Error in publish_post: {e}")
        return jsonify({"success": False, "error": str(e)})

@app.route("/save_favorite", methods=["POST"])
def save_favorite():
    try:
        post_content = request.form.get("post_content", "")
        metadata = json.loads(request.form.get("metadata", "{}"))
        success = tg_manager.save_to_favorites(post_content, metadata)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/get_favorites", methods=["GET"])
def get_favorites():
    favorites = tg_manager.get_favorites()
    return jsonify({"favorites": favorites})

@app.route("/delete_favorite", methods=["POST"])
def delete_favorite():
    try:
        post_id = int(request.form.get("post_id", 0))
        success = tg_manager.delete_favorite(post_id)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/schedule_post", methods=["POST"])
def schedule_post():
    try:
        post_content = request.form.get("post_content", "")
        publish_at = request.form.get("publish_at", "")
        metadata = json.loads(request.form.get("metadata", "{}"))
        success = tg_manager.schedule_post(post_content, publish_at, metadata)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/get_scheduled", methods=["GET"])
def get_scheduled():
    scheduled = tg_manager.get_scheduled()
    return jsonify({"scheduled": scheduled})

@app.route("/delete_scheduled", methods=["POST"])
def delete_scheduled():
    try:
        post_id = int(request.form.get("post_id", 0))
        success = tg_manager.delete_scheduled(post_id)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/check_telegram_config", methods=["GET"])
def check_telegram_config():
    token = os.getenv("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN)
    channel = os.getenv("TELEGRAM_CHANNEL_ID", TELEGRAM_CHANNEL_ID)
    configured = bool(token and channel)
    print(f"DEBUG: token={token[:10]}..., channel={channel}, configured={configured}")
    return jsonify({"configured": configured})

if __name__ == "__main__":
    app.run(debug=True)
