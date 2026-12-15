from aiogram.types import Message


async def get_photo(message: Message, bot) -> bytes | None:
    if not message.photo:
        return None

    photo = message.photo[-1]
    file = await bot.get_file(photo.file_id)

    from io import BytesIO

    buffer = BytesIO()
    await bot.download_file(file.file_path, buffer)

    return buffer.getvalue()
