import asyncio
import logging
from typing import Optional

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from backend.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


bot = Bot(
    token=settings.telegram_bot_token,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()


WEBAPP_URL = "https://kitnufcxz.github.io/CRM"


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Открыть CRM",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ]
    )
    await message.answer(
        "Добро пожаловать в мини CRM для Vinted.\nНажмите кнопку ниже, чтобы открыть WebApp.",
        reply_markup=keyboard,
    )


async def notify_sale(
    telegram_id: int,
    item_title: str,
    price: float,
    admin_username: Optional[str] = None,
) -> None:
    text = (
        "📦 У вас купили товар\n\n"
        f"Название:\n{item_title}\n\n"
        f"Цена:\n{price} €\n\n"
        "Проверьте заказ, внесите корректировки в цену и отправьте этикетку."
    )
    if admin_username:
        text += f"\n\n@{admin_username}"

    try:
        await bot.send_message(chat_id=telegram_id, text=text)
    except Exception as e:  # noqa: BLE001
        logger.error("Failed to send sale notification to %s: %s", telegram_id, e)


async def main() -> None:
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

