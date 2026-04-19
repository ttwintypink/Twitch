# Twitch -> Telegram Live Bot

Бот отслеживает начало стрима на Twitch и отправляет красивое уведомление в Telegram-канал.

## Что умеет
- Проверяет, начался ли стрим у `mr_ylbibashka`
- Не шлёт дубли на один и тот же эфир
- Прикладывает картинку `preview.jpg`
- Вставляет название стрима и категорию
- Генерирует случайное слово для фразы `Кто с тг, пишите «...».`
- Добавляет 3 цитатные строки со ссылкой на Twitch

## Установка
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Заполни `.env`:
- `TWITCH_CLIENT_ID`
- `TWITCH_CLIENT_SECRET`
- `TELEGRAM_BOT_TOKEN`

## Запуск
```bash
python bot.py
```

## Telegram
Добавь бота в канал и дай ему право публиковать сообщения.

## Linux / systemd
Пример сервиса:

```ini
[Unit]
Description=Twitch to Telegram Live Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/twitch_tg_live_bot
ExecStart=/opt/twitch_tg_live_bot/.venv/bin/python /opt/twitch_tg_live_bot/bot.py
Restart=always
RestartSec=5
User=root

[Install]
WantedBy=multi-user.target
```
