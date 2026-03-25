"""
BHARAT AI v3 — WhatsApp Client
Twilio se send/receive + conversation management
"""

import logging
from twilio.rest import Client
from config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_WHATSAPP_NUMBER,
    HISTORY_MAX
)

logger  = logging.getLogger(__name__)
_twilio = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# In-memory conversation store
_conversations: dict[str, list[dict]] = {}


# ── History Management ───────────────────────────────

def get_history(phone: str) -> list[dict]:
    return _conversations.get(phone, [])

def add_to_history(phone: str, role: str, content: str):
    if phone not in _conversations:
        _conversations[phone] = []
    _conversations[phone].append({"role": role, "content": content})
    if len(_conversations[phone]) > HISTORY_MAX:
        _conversations[phone] = _conversations[phone][-HISTORY_MAX:]

def clear_history(phone: str):
    if phone in _conversations:
        del _conversations[phone]
    logger.info("History cleared: ...%s", phone[-4:])

def active_users() -> int:
    return len(_conversations)


# ── Send Message ─────────────────────────────────────

def send_message(to: str, body: str):
    """WhatsApp pe message bhejo — auto-split 1500+ chars"""
    if not body:
        return
    try:
        chunks = _split(body)
        for chunk in chunks:
            _twilio.messages.create(
                from_=TWILIO_WHATSAPP_NUMBER,
                to=to,
                body=chunk
            )
        logger.info("Sent %d chunk(s) → ...%s", len(chunks), to[-4:])
    except Exception as e:
        logger.error("Twilio send error: %s", e)


def _split(text: str, limit: int = 1500) -> list[str]:
    """Newline-aware message splitter"""
    if len(text) <= limit:
        return [text]
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 <= limit:
            current += line + "\n"
        else:
            if current:
                chunks.append(current.strip())
            current = line + "\n"
    if current:
        chunks.append(current.strip())
    return chunks or [text[:limit]]
