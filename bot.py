import asyncio
import json
import logging
import os
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

import aiohttp
from dotenv import load_dotenv


load_dotenv()


BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = Path(os.getenv("STATE_FILE", str(BASE_DIR / "state.json")))
PREVIEW_IMAGE_PATH = Path(os.getenv("PREVIEW_IMAGE_PATH", str(BASE_DIR / "preview.jpg")))
TWITCH_TOKEN_URL = "https://id.twitch.tv/oauth2/token"
TWITCH_STREAMS_URL = "https://api.twitch.tv/helix/streams"
TELEGRAM_API_BASE = "https://api.telegram.org"

WORDS = [
    "плюс", "тут", "я с тг", "залетел", "на месте", "смотрю", "гоу", "погнали",
    "легенда", "ракета", "огонь", "кайф", "прибыл", "ворвался", "онлайн", "живой",
]

QUOTES = [
    "когда чат сильнее сна",
    "сейчас будет красиво",
    "тот самый вайб уже в эфире",
    "залетай, пока всё самое интересное только начинается",
    "сегодня без тихих посиделок — будет шумно",
    "врубай и пиши в чат, что ты с тг",
    "эфир пошёл, время собирать своих",
    "лучший момент зайти — прямо сейчас",
    "кто не зашёл сразу, тот потом догоняет по хайлайтам",
    "стрим включён, значит пора наводить суету",
]


@dataclass
class Config:
    twitch_client_id: str
    twitch_client_secret: str
    twitch_user_login: str
    telegram_bot_token: str
    telegram_chat_id: str
    check_interval_seconds: int = 60
    request_timeout_seconds: int = 20

    @classmethod
    def from_env(cls) -> "Config":
        required = {
            "TWITCH_CLIENT_ID": os.getenv("TWITCH_CLIENT_ID", "").strip(),
            "TWITCH_CLIENT_SECRET": os.getenv("TWITCH_CLIENT_SECRET", "").strip(),
            "TWITCH_USER_LOGIN": os.getenv("TWITCH_USER_LOGIN", "mr_ylbibashka").strip(),
            "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
            "TELEGRAM_CHAT_ID": os.getenv("TELEGRAM_CHAT_ID", "@AristocratiaBoys").strip(),
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

        return cls(
            twitch_client_id=required["TWITCH_CLIENT_ID"],
            twitch_client_secret=required["TWITCH_CLIENT_SECRET"],
            twitch_user_login=required["TWITCH_USER_LOGIN"],
            telegram_bot_token=required["TELEGRAM_BOT_TOKEN"],
            telegram_chat_id=required["TELEGRAM_CHAT_ID"],
            check_interval_seconds=max(15, int(os.getenv("CHECK_INTERVAL_SECONDS", "60"))),
            request_timeout_seconds=max(5, int(os.getenv("REQUEST_TIMEOUT_SECONDS", "20"))),
        )


class StateStore:
    def __init__(self, path: Path):
        self.path = path
        self.data = {
            "last_notified_stream_id": None,
            "last_seen_live_stream_id": None,
            "last_seen_started_at": None,
            "last_status": "unknown",
        }
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self.data.update(loaded)
        except Exception as exc:
            logging.warning("Failed to load state file %s: %s", self.path, exc)

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    @property
    def last_notified_stream_id(self) -> Optional[str]:
        return self.data.get("last_notified_stream_id")

    @last_notified_stream_id.setter
    def last_notified_stream_id(self, value: Optional[str]) -> None:
        self.data["last_notified_stream_id"] = value

    @property
    def last_seen_live_stream_id(self) -> Optional[str]:
        return self.data.get("last_seen_live_stream_id")

    @last_seen_live_stream_id.setter
    def last_seen_live_stream_id(self, value: Optional[str]) -> None:
        self.data["last_seen_live_stream_id"] = value

    @property
    def last_seen_started_at(self) -> Optional[str]:
        return self.data.get("last_seen_started_at")

    @last_seen_started_at.setter
    def last_seen_started_at(self, value: Optional[str]) -> None:
        self.data["last_seen_started_at"] = value

    @property
    def last_status(self) -> str:
        return self.data.get("last_status", "unknown")

    @last_status.setter
    def last_status(self, value: str) -> None:
        self.data["last_status"] = value


class TwitchClient:
    def __init__(self, session: aiohttp.ClientSession, config: Config):
        self.session = session
        self.config = config
        self._access_token: Optional[str] = None
        self._token_expiry: Optional[datetime] = None

    async def _ensure_token(self) -> None:
        if self._access_token and self._token_expiry and datetime.now(timezone.utc) < self._token_expiry:
            return

        payload = {
            "client_id": self.config.twitch_client_id,
            "client_secret": self.config.twitch_client_secret,
            "grant_type": "client_credentials",
        }
        async with self.session.post(TWITCH_TOKEN_URL, params=payload) as response:
            text = await response.text()
            if response.status != 200:
                raise RuntimeError(f"Twitch token request failed [{response.status}]: {text}")
            data = json.loads(text)

        self._access_token = data["access_token"]
        expires_in = int(data.get("expires_in", 0))
        self._token_expiry = datetime.now(timezone.utc) + timedelta(seconds=max(0, expires_in - 120))
        logging.info("Obtained new Twitch app access token")

    async def get_stream(self) -> Optional[dict[str, Any]]:
        await self._ensure_token()
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Client-Id": self.config.twitch_client_id,
        }
        params = {"user_login": self.config.twitch_user_login}
        async with self.session.get(TWITCH_STREAMS_URL, headers=headers, params=params) as response:
            text = await response.text()
            if response.status != 200:
                raise RuntimeError(f"Twitch streams request failed [{response.status}]: {text}")
            data = json.loads(text)

        streams = data.get("data", [])
        return streams[0] if streams else None


class TelegramClient:
    def __init__(self, session: aiohttp.ClientSession, config: Config):
        self.session = session
        self.config = config

    async def send_live_message(self, stream: dict[str, Any]) -> dict[str, Any]:
        caption = build_live_caption(stream, self.config.twitch_user_login)
        if PREVIEW_IMAGE_PATH.exists():
            return await self._send_photo(caption)
        return await self._send_message(caption)

    async def _send_message(self, text: str) -> dict[str, Any]:
        payload = {
            "chat_id": self.config.telegram_chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }
        endpoint = f"{TELEGRAM_API_BASE}/bot{self.config.telegram_bot_token}/sendMessage"
        async with self.session.post(endpoint, json=payload) as response:
            body = await response.text()
            if response.status != 200:
                raise RuntimeError(f"Telegram sendMessage failed [{response.status}]: {body}")
            data = json.loads(body)
            if not data.get("ok"):
                raise RuntimeError(f"Telegram API error: {body}")
            return data

    async def _send_photo(self, caption: str) -> dict[str, Any]:
        endpoint = f"{TELEGRAM_API_BASE}/bot{self.config.telegram_bot_token}/sendPhoto"
        form = aiohttp.FormData()
        form.add_field("chat_id", self.config.telegram_chat_id)
        form.add_field("caption", caption)
        form.add_field("parse_mode", "HTML")
        form.add_field(
            "photo",
            PREVIEW_IMAGE_PATH.read_bytes(),
            filename=PREVIEW_IMAGE_PATH.name,
            content_type="image/jpeg",
        )
        async with self.session.post(endpoint, data=form) as response:
            body = await response.text()
            if response.status != 200:
                raise RuntimeError(f"Telegram sendPhoto failed [{response.status}]: {body}")
            data = json.loads(body)
            if not data.get("ok"):
                raise RuntimeError(f"Telegram API error: {body}")
            return data


class StreamWatcher:
    def __init__(self, config: Config):
        self.config = config
        self.state = StateStore(STATE_FILE)

    async def run(self) -> None:
        timeout = aiohttp.ClientTimeout(total=self.config.request_timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            twitch = TwitchClient(session, self.config)
            telegram = TelegramClient(session, self.config)

            logging.info(
                "Watcher started for Twitch login '%s' -> Telegram '%s'",
                self.config.twitch_user_login,
                self.config.telegram_chat_id,
            )

            while True:
                try:
                    await self.check_once(twitch, telegram)
                except Exception:
                    logging.exception("Check cycle failed")
                await asyncio.sleep(self.config.check_interval_seconds)

    async def check_once(self, twitch: TwitchClient, telegram: TelegramClient) -> None:
        stream = await twitch.get_stream()

        if stream is None:
            if self.state.last_status != "offline":
                logging.info("Channel is offline now")
            self.state.last_status = "offline"
            self.state.last_seen_live_stream_id = None
            self.state.last_seen_started_at = None
            self.state.last_notified_stream_id = None
            self.state.save()
            return

        stream_id = stream.get("id")
        started_at = stream.get("started_at")
        title = stream.get("title") or "Без названия"

        logging.info("Live detected: id=%s started_at=%s title=%r", stream_id, started_at, title)

        self.state.last_status = "live"
        self.state.last_seen_live_stream_id = stream_id
        self.state.last_seen_started_at = started_at

        if stream_id and stream_id != self.state.last_notified_stream_id:
            telegram_response = await telegram.send_live_message(stream)
            self.state.last_notified_stream_id = stream_id
            self.state.save()
            logging.info(
                "Telegram notification sent successfully: message_id=%s",
                telegram_response.get("result", {}).get("message_id"),
            )
        else:
            self.state.save()
            logging.info("Stream already notified, skipping duplicate send")


def build_live_caption(stream: dict[str, Any], twitch_login: str) -> str:
    title = escape_html(stream.get("title") or "Без названия")
    game_name = escape_html(stream.get("game_name") or "Не указана")
    word = escape_html(random.choice(WORDS))
    url = f"https://twitch.tv/{twitch_login}"
    quote_block = "\n".join(
        f"<blockquote>{escape_html(url)} — {escape_html(random.choice(QUOTES))}</blockquote>" for _ in range(3)
    )
    return (
        "<b>У нас запустился стрим! 🔴</b>\n\n"
        f"<b>Название стрима:</b> <i>{title}</i>\n"
        f"<b>Категория:</b> <i>{game_name}</i>\n\n"
        f"<b>Кто с тг, пишите «{word}».</b>\n\n"
        f"{quote_block}"
    )


def escape_html(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def setup_logging() -> None:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
    )


async def main() -> None:
    setup_logging()
    config = Config.from_env()
    watcher = StreamWatcher(config)
    await watcher.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Stopped by user")
