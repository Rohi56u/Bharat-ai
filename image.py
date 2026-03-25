"""
BHARAT AI v3 — Image Handler
Groq Vision (Llama 4) se image analysis
"""

import base64
import logging
import httpx
from openai import OpenAI
from config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_VISION_MODEL
from prompts import IMAGE_PROMPT

logger = logging.getLogger(__name__)
_client = None


def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)
    return _client


async def analyze_image(
    image_url: str,
    twilio_auth: tuple,
    user_question: str = ""
) -> str:
    """Image → Hindi description"""
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.get(image_url, auth=twilio_auth, timeout=20)
            resp.raise_for_status()

        ct         = resp.headers.get("content-type", "image/jpeg").split(";")[0].strip()
        image_b64  = base64.standard_b64encode(resp.content).decode()
        question   = user_question if user_question else "Is image mein kya hai? Hindi mein batao."

        response = _get_client().chat.completions.create(
            model=GROQ_VISION_MODEL,
            messages=[
                {"role": "system", "content": IMAGE_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{ct};base64,{image_b64}"}
                        },
                        {"type": "text", "text": question}
                    ]
                }
            ],
            max_tokens=500
        )
        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error("Image analysis error: %s", e)
        return (
            "Maafi chahta hoon, image abhi samajh nahi aaya. 🙏\n"
            "Kya text mein sawaal likh sakte hain?"
        )
