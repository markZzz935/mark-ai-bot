secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not Config.WEBHOOK_SECRET or not hmac.compare_digest(
        secret, Config.WEBHOOK_SECRET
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

    render_url = os.getenv("RENDER_EXTERNAL_URL").rstrip("/")

    await bot.set_webhook(
        url=render_url + "/telegram-webhook",
        secret_token=Config.WEBHOOK_SECRET
    )

    app.state.bot = bot


@app.on_event("shutdown")
async def shutdown():
    if hasattr(app.state, "bot"):
        await app.state.bot.session.close()

    await database.close()
