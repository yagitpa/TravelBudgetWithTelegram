# Travel Budget Calculator & Telegram Publisher

Веб-приложение для расчёта бюджета путешествия по Европе с возможностью публикации постов в Telegram-канал.

## Структура проекта

```
travel_budget/
├── app.py                  # Основной Flask-приложение
├── config.py               # Конфигурация (API ключи, токены)
├── telegram_module.py      # Модуль для работы с Telegram API
├── requirements.txt        # Зависимости Python
├── .gitignore             # Исключения для Git
├── static/
│   └── style.css          # Стили интерфейса
├── templates/
│   └── index.html         # Главная страница (Jinja2)
└── data/
    ├── favorites.json      # Сохранённые посты (избранное)
    └── scheduled.json      # Запланированные посты
```

## Возможности

- **Расчёт бюджета**: ввод параметров поездки → AI (через ProxyAPI) рассчитывает стоимость.
- **Диаграмма**: круговая диаграмма расходов (Chart.js).
- **Telegram-публикация**: автоматическая генерация поста и отправка в канал.
- **Избранное**: сохранение постов локально (JSON-файлы в `data/`).
- **Безопасность**: секреты в `config.py` (добавлен в `.gitignore`).

## Быстрый старт

1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```

2. Настройте `config.py`:
   ```python
   PROXYAPI_KEY = "ваш_ключ_proxyapi"
   TELEGRAM_BOT_TOKEN = "ваш_токен_бота"
   TELEGRAM_CHANNEL_ID = "@ваш_канал"  # или ID вида -100...
   ```

3. Запустите сервер:
   ```bash
   python app.py
   ```

4. Откройте в браузере: `http://localhost:5000`

## Используемые технологии

- **Backend**: Python 3, Flask
- **Frontend**: HTML5, CSS3, JavaScript (Chart.js)
- **AI**: OpenAI GPT-4o (через ProxyAPI)
- **Telegram**: Bot API (отправка сообщений в канал)
- **Хранение**: локальные JSON-файлы (`data/`)

## Примечание

Бот должен быть добавлен в канал как **администратор** с правами на публикацию сообщений.
