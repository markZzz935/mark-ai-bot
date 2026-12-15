import httpx
import base64
from app.config import Config


MODEL = "@cf/meta/llama-4-scout-17b-16e-instruct"


async def ask_ai(text: str, history: list = None, photo: bytes = None) -> str:
    if not Config.AI_API_KEY:
        return "Не настроен ключ Cloudflare AI."

    messages = history or []

    content = [{"type": "text", "text": text}]

    if photo:
        image_base64 = base64.b64encode(photo).decode("utf-8")
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/jpeg;base64,{image_base64}"
            }
        })

    messages.append({
        "role": "user",
        "content": content
    })

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{Config.CLOUDFLARE_ACCOUNT_ID}/ai/run/{MODEL}"
    )

    headers = {
        "Authorization": f"Bearer {Config.AI_API_KEY}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            url,
            headers=headers,
            json={"messages": messages}
        )

        response.raise_for_status()
        result = response.json()

    return result["result"]["response"]
