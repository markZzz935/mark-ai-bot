import os
import hmac
from io import BytesIO

from aiogram import Bot, Dispatcher
from aiogram.types import Message, Update
from fastapi import FastAPI, Request, HTTPException

from app.config import Config
from app.ai_service import ask_ai
from app.database import Database


app = FastAPI()
dp = Dispatcher()
database = Database()


@dp.message()
async def handle_message(message: Message, bot: Bot):
    if not message.from_user:
        return

    user_id = message.from_user.id
    photo_data = None

    user_text = message.text or message.caption or ""

    if message.photo:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)

        buffer = BytesIO()
        await bot.download_file(file.file_path, buffer)
        photo_data = buffer.getvalue()

        if not user_text:
            user_text = "Помоги разобраться с заданием на фотографии."

    elif not user_text:
        await message.answer(
            "Отправь мне текст или фотографию задания."
        )
        return

    try:
        history = await database.get_history(user_id)

        answer = await ask_ai(
            user_text,
            history=history,
            photo=photo_data
        )

        saved_text = user_text
        if photo_data:
            saved_text += " [Пользователь отправил фотографию]"

        await database.save_message(
            user_id, "user", saved_text
        )

        await database.save_message(
            user_id, "assistant", answer
        )

        for i in range(0, len(answer), 4000):
            await message.answer(answer[i:i + 4000])

    except Exception:
        await message.answer(
            "Извини, сейчас не получилось обработать запрос. "
            "Попробуй немного позже."
        )
        raise


@app.get("/")
async def home():
    return {"status": "Марк AI работает"}


@app.post("/telegram-webhook")
async def telegram_webhook(request: Request):
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not hmac.compare_digest(
        secret, Config.WEBHOOK_SECRET or ""
    ):
        raise HTTPException(status_code=403)

    bot = request.app.state.bot

    update = Update.model_validate(
        await request.json(),
        context={"bot": bot}
    )

    await dp.feed_update(bot, update)

    return {"ok": True}


@app.on_event("startup")
async def startup():
    required = [
        Config.BOT_TOKEN,
        Config.AI_API_KEY,
        Config.CLOUDFLARE_ACCOUNT_ID,
        Config.DATABASE_URL,
        Config.WEBHOOK_SECRET,
        os.getenv("RENDER_EXTERNAL_URL"),
    ]

    if not all(required):
        raise RuntimeError(
            "Не заданы все необходимые переменные окружения."
        )

    bot = Bot(token=Config.BOT_TOKEN)

    await database.connect()

    await bot.set_webhook(
        url=os.getenv("RENDER_EXTERNAL_URL")
        + "/telegram-webhook",
        secret_token=Config.WEBHOOK_SECRET
    )

    app.state.bot = bot


@app.on_event("shutdown")
async def shutdown():
    if hasattr(app.state, "bot"):
        await app.state.bot.session.close()

    await database.close()
