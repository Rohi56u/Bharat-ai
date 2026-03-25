"""
BHARAT AI v3 — Main Application
Level 2: LangGraph Multi-Agent + mem0 + faster-whisper + Hybrid Search
No login. No barriers. Sab ke liye.
"""

import os
import logging
import asyncio
import uvicorn
from fastapi import FastAPI, Form, Request
from fastapi.responses import Response

# ── Ensure directories exist FIRST ──────────────────
for d in ["logs", "cache", "audio", "docs_store", "chroma_db"]:
    os.makedirs(d, exist_ok=True)

# ── Logging ──────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/app.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)

# ── Imports (after dirs exist) ───────────────────────
from config import APP_PORT, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN
from core.graph.graph import run_graph_sync, get_graph
from core.whatsapp.client import (
    get_history, add_to_history,
    clear_history, send_message, active_users
)
from core.handlers.voice    import voice_to_text
from core.handlers.image    import analyze_image
from core.handlers.document import process_document
from core.memory.rag        import delete_user_memory, get_stats
from core.memory.mem0_handler import delete_mem0

# ── FastAPI ──────────────────────────────────────────
app = FastAPI(
    title       = "Bharat AI v3",
    description = "LangGraph Multi-Agent + mem0 + faster-whisper + Hybrid Search",
    version     = "3.0.0"
)


# ── Startup ──────────────────────────────────────────
@app.on_event("startup")
async def startup():
    logger.info("🚀 Bharat AI v3 starting up...")
    # Pre-warm graph
    try:
        get_graph()
        logger.info("✅ LangGraph pre-warmed")
    except Exception as e:
        logger.error("Graph warm-up failed: %s", e)


# ── Routes ───────────────────────────────────────────

@app.get("/")
async def home():
    return {
        "name":    "Bharat AI v3",
        "status":  "✅ Running",
        "version": "3.0 — LangGraph + mem0 + faster-whisper",
        "active_users": active_users(),
        "features": [
            "LangGraph Multi-Agent Pipeline",
            "mem0 Smart Memory (auto-extract facts)",
            "ChromaDB RAG + Cross-Encoder Reranking",
            "faster-whisper Hindi Voice (90%+ accuracy)",
            "Hybrid Web Search (Tavily + DuckDuckGo)",
            "Groq Vision Image Analysis",
            "PDF Document Processing",
            "No Login — Direct Use"
        ]
    }

@app.get("/health")
async def health():
    return {"ok": True}

@app.get("/stats/{phone_suffix}")
async def stats(phone_suffix: str):
    """Debug stats — last 6 digits of phone"""
    return {
        "rag":   get_stats(phone_suffix),
        "users": active_users()
    }


# ── Main WhatsApp Webhook ─────────────────────────────

@app.post("/whatsapp")
async def whatsapp_webhook(
    request:           Request,
    From:              str = Form(...),
    Body:              str = Form(default=""),
    MediaUrl0:         str = Form(default=None),
    MediaContentType0: str = Form(default=None),
    NumMedia:          str = Form(default="0"),
):
    """
    Twilio → yahan aata hai har WhatsApp message.
    Text, Voice, Image, PDF — sab handle.
    """
    user_phone  = From
    user_msg    = Body.strip()
    twilio_auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    num_media   = int(NumMedia or "0")

    logger.info(
        "Incoming | ...%s | media=%d | '%s'",
        user_phone[-4:], num_media, user_msg[:60]
    )

    # ══ MEDIA HANDLING ════════════════════════════════
    if num_media > 0 and MediaUrl0 and MediaContentType0:
        ctype = MediaContentType0.lower()

        # Voice message
        if "audio" in ctype or "ogg" in ctype:
            transcribed = await voice_to_text(MediaUrl0, twilio_auth)
            if transcribed:
                user_msg = transcribed
                logger.info("Voice transcribed: '%s'", user_msg[:60])
            else:
                send_message(
                    user_phone,
                    "Maafi chahta hoon, aawaz samajh nahi aaya. 🙏\n"
                    "Kya text mein likh sakte hain?"
                )
                return Response(content="", status_code=200)

        # Image
        elif "image" in ctype:
            reply = await analyze_image(MediaUrl0, twilio_auth, user_msg)
            send_message(user_phone, reply)
            return Response(content="", status_code=200)

        # PDF / Document
        elif "pdf" in ctype or "msword" in ctype or "document" in ctype:
            reply = await process_document(
                MediaUrl0, MediaContentType0, twilio_auth, user_phone
            )
            send_message(user_phone, reply)
            return Response(content="", status_code=200)

        # Unknown media
        else:
            send_message(
                user_phone,
                "Yeh file type abhi support nahi. 🙏\n"
                "Text, voice, image ya PDF bhejein."
            )
            return Response(content="", status_code=200)

    # ══ EMPTY MESSAGE ══════════════════════════════════
    if not user_msg:
        send_message(
            user_phone,
            "Namaste! 🙏 Main Bharat AI hoon — aapka dost.\n\n"
            "Koi bhi sawaal poochho:\n"
            "🌾 Kheti  🏥 Sehat  📋 Sarkari kaam\n"
            "📚 Padhai  💰 Paisa  🔍 Kuch bhi\n\n"
            "Text ya voice — dono mein jawab dunga! 😊\n\n"
            "_'help' likhein — full guide ke liye_"
        )
        return Response(content="", status_code=200)

    # ══ SPECIAL COMMANDS ═══════════════════════════════
    lower_msg = user_msg.lower().strip()

    if lower_msg in ["reset", "naya", "start over", "dobara shuru", "clear"]:
        clear_history(user_phone)
        delete_user_memory(user_phone)
        delete_mem0(user_phone)
        send_message(user_phone, "✅ Sab kuch clear! Naya sawaal poochho. 😊")
        return Response(content="", status_code=200)

    if lower_msg in ["help", "madad", "guide", "?"]:
        send_message(
            user_phone,
            "📖 *Bharat AI — Guide*\n\n"
            "✍️ *Text:* Koi bhi sawaal likhein\n"
            "🎤 *Voice:* Hindi mein bolein\n"
            "📸 *Photo:* Bhejein — kya hai bataunga\n"
            "📄 *PDF:* Bhejein — padhke jawab dunga\n\n"
            "🔄 *reset* — Naya start\n"
            "❓ *help* — Yeh guide\n\n"
            "✨ Mujhe yaad rehta hai aapki baatein!\n"
            "Ek baar batao — baar baar mat kehna. 🧠\n\n"
            "_Koi login nahi. Koi signup nahi. Seedha kaam._ 🙏"
        )
        return Response(content="", status_code=200)

    # ══ MAIN AI — LANGGRAPH PIPELINE ═══════════════════
    history = get_history(user_phone)

    # LangGraph graph.invoke() is synchronous — run in thread
    # asyncio.to_thread handles this cleanly without nested loop issues
    ai_reply = await asyncio.to_thread(
        run_graph_sync, user_msg, user_phone, history
    )

    # Update conversation history
    add_to_history(user_phone, "user",      user_msg)
    add_to_history(user_phone, "assistant", ai_reply)

    # Send reply
    send_message(user_phone, ai_reply)
    return Response(content="", status_code=200)


# ── Run ──────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("🚀 Starting Bharat AI v3 on port %d", APP_PORT)
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=APP_PORT,
        reload=False,           # Production mein False
        workers=1               # 1 worker — shared memory ke liye
    )
